"""Trusted renderer profiles for the shared shard executor.

No shell command is accepted from workflow input. The audit profile writes only
small timing markers. RC1 preserves the existing pinned renderer and encoder.
"""
import json
import os
import subprocess
import time
from pathlib import Path

from matrix_plan import ROOT, decode_matrix


def validate(profile, stage, resolution, matrix, allow_render=False, branch=None):
    parts, keys = decode_matrix(matrix)
    if stage not in ("pilot", "held", "regular"):
        raise ValueError("Invalid execution stage")
    branch = branch if branch is not None else os.environ.get("GITHUB_REF_NAME", "")
    if profile == "audit":
        if resolution != "none" or branch not in ("render-control-v8", "render-control-v9"):
            raise ValueError("Audit profile restricted to isolated V8/V9 branches")
        if any(b not in ("B01", "B02") or f > (16 if b == "B01" else 12) for b, f in keys):
            raise ValueError("Unexpected synthetic unit")
    elif profile == "rc1":
        if not allow_render or not (branch == "rc1-ep02-production" or branch.startswith("rc1-ep02-recovery-")):
            raise ValueError("RC1 requires explicit authorization on an approved production branch")
        req = json.loads((ROOT / "rc1-ep02/render-request.json").read_text())
        mode, reuse = req["mode"], req.get("reuse", False)
        if type(reuse) is not bool or mode not in ("smoke", "preview", "final", "patch"):
            raise ValueError("Invalid approved request")
        if reuse and mode not in ("preview", "final"):
            raise ValueError("Invalid reuse mode")
        if branch.startswith("rc1-ep02-recovery-") and not (mode == "patch" or (mode == "final" and reuse)):
            raise ValueError("Recovery branch mode not allowed")
        expected = req["resolution"] if mode == "patch" else "1080x1920" if mode == "final" else "540x960"
        if resolution not in ("540x960", "1080x1920") or resolution != expected:
            raise ValueError("Resolution does not match approved request")
        if mode == "final" and not (ROOT / "rc1-ep02/final-approved").stat().st_size:
            raise ValueError("Final render requires approval marker")
        command = ["python3", "rc1-ep02/shards.py", mode] + (["--reuse"] if reuse else [])
        approved, approved_keys = decode_matrix(json.loads(subprocess.check_output(command, cwd=ROOT, text=True, timeout=90)))
        if keys - approved_keys or (stage == "regular" and keys != approved_keys):
            raise ValueError("Execution matrix exceeds approved frame request")
        if (reuse or mode == "smoke") and set(parts) - set(approved):
            raise ValueError("Cannot change recovery or smoke shard identities")
    else:
        raise ValueError("Unknown renderer profile")
    return parts, keys


def suffix(profile):
    return ".tick" if profile == "audit" else ".png"


def output_path(profile, shard):
    return Path("shard") / (shard["name"] + (".json" if profile == "audit" else ".mp4"))


def artifact_name(profile, stage, name, attempt):
    return f"v8-output-{stage}-{name}-a{attempt}" if profile == "audit" else f"shot-{name}"


def execute(profile, phase, shard, resolution):
    """Return original workload failure status; do not swallow renderer errors."""
    first, last, beat = shard["first"], shard["last"], shard["beat"]
    frames = Path("shard/frames")
    output = output_path(profile, shard)
    count = last - first + 1
    if phase == "setup":
        if profile == "audit":
            time.sleep(0.05)
            return 0
        return subprocess.run(["bash", "rc1-ep02/setup.sh"], cwd=ROOT).returncode
    if phase == "render":
        frames.mkdir(parents=True, exist_ok=False)
        if profile == "audit":
            for frame in range(first, last + 1):
                time.sleep(0.4 if beat == "B01" else 0.2)
                (frames / f"{frame:04d}.tick").write_text(str(frame) + "\n")
            return 0
        return subprocess.run(["xvfb-run", "-a", "blender", "-b",
                               "source/MODERN_CITY_OPTIMIZED_WORKING.blend",
                               "--python-exit-code", "1", "--python", "rc1-ep02/render.py", "--",
                               beat, str(first), str(last), resolution, str(frames)], cwd=ROOT).returncode
    if phase == "encode":
        if output.exists():
            raise ValueError("Refuse stale output")
        if profile == "audit":
            output.write_text(json.dumps({"kind": "synthetic_audit", **shard, "units": count}) + "\n")
            return 0
        rc = subprocess.run(["ffmpeg", "-v", "error", "-framerate", "24", "-start_number", str(first),
                             "-i", str(frames / "%04d.png"), "-frames:v", str(count), "-c:v", "libx264",
                             "-preset", "fast", "-crf", "16", "-threads", "4", "-pix_fmt", "yuv420p", str(output)],
                            cwd=ROOT).returncode
        if rc:
            return rc
        observed = subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0",
                    "-show_entries", "stream=nb_frames", "-of", "csv=p=0", str(output)], cwd=ROOT, text=True).strip()
        return 0 if observed == str(count) else 1
    raise ValueError("Unknown workload phase")
