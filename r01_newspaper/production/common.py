"""Input and identity helpers for R01 proofs and independent story-shot bakes."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]
AUTHOR_PIN = "709befbdfc002d8065014fffa1e86fe174f5b930"
PROOFS = ("opening", "baker", "climax")
RENDER_MODES = PROOFS + ("story",)


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def canonical_digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def project_path(value):
    path = (ROOT / value).resolve()
    if not path.is_relative_to(ROOT.resolve()):
        raise ValueError(f"R01 input path leaves the project: {value}")
    return path


def set_module_name(proof):
    return "full_sets" if proof == "story" else "r01_sets"


def scope_key(job, bake):
    """Separate story shots and explicitly named benchmark variants."""
    if job["proof"] == "story":
        shot_id = bake.get("r01", {}).get("shot_id")
        if not isinstance(shot_id, str) or not shot_id or not all(c.isalnum() or c in "_-" for c in shot_id):
            raise ValueError(f"Story bake needs a filename-safe shot_id: {job['id']}")
        if job.get("shot_id", shot_id) != shot_id:
            raise ValueError(f"Job shot_id differs from its bake: {job['id']}")
        key = "story_" + shot_id
    else:
        key = job["proof"]
    variant = job.get("render_variant")
    if variant is not None:
        if not isinstance(variant, str) or not variant or not all(c.isalnum() or c in "_-" for c in variant):
            raise ValueError(f"Invalid render_variant: {job['id']}")
        key += "__" + variant
    return key


def selected_frames(job, length):
    if job.get("frame_list") is not None:
        if "start" in job or "end" in job:
            raise ValueError(f"Use frame_list or start/end, not both: {job['id']}")
        frames = [int(frame) for frame in job["frame_list"]]
    else:
        frames = list(range(int(job["start"]), int(job["end"]) + 1))
    if not frames or len(frames) != len(set(frames)) or min(frames) < 1 or max(frames) > length:
        raise ValueError(f"Invalid frame coverage in {job['id']}: bake has {length} frames")
    if frames != sorted(frames):
        raise ValueError(f"Frame scope must be ordered: {job['id']}")
    return frames


def load_config(path=None):
    path = Path(path) if path else ROOT / "production/run_config.json"
    config = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(config.get("task_id"), str) or not config["task_id"].strip():
        raise ValueError("An explicit task_id is required")
    if config.get("fps") != 30:
        raise ValueError("R01 bakes are authored at 30 fps")
    width, height = (int(value) for value in config["resolution"].split("x"))
    if min(width, height, int(config.get("samples", 16))) < 1:
        raise ValueError("Resolution and samples must be positive")
    jobs = config.get("jobs") or []
    if not jobs or len({job["id"] for job in jobs}) != len(jobs):
        raise ValueError("Job IDs must be present and unique")
    bakes = {}
    bake_digests = {}
    coverage = {}
    for job in jobs:
        if job["proof"] not in RENDER_MODES:
            raise ValueError(f"Unknown R01 proof: {job['proof']}")
        if not all(char.isalnum() or char in "_-" for char in job["id"]):
            raise ValueError("Job IDs may contain letters, digits, underscore and hyphen")
        bake_path = project_path(job["bake"])
        expected = job.get("bake_sha256")
        if job["bake"] not in bake_digests:
            bake_digests[job["bake"]] = digest(bake_path)
        actual = bake_digests[job["bake"]]
        if not expected or actual != expected:
            raise ValueError(f"Bake hash mismatch or missing in {job['id']}: {actual}")
        if job["bake"] not in bakes:
            bakes[job["bake"]] = json.loads(bake_path.read_text(encoding="utf-8"))
        bake = bakes[job["bake"]]
        if bake["fps"] != config["fps"]:
            raise ValueError(f"Bake FPS mismatch: {job['id']}")
        proof_in_bake = bake.get("r01", {}).get("proof")
        if proof_in_bake and proof_in_bake != job["proof"]:
            raise ValueError(f"Wrong proof bake: {job['id']}")
        if job["proof"] == "story" and not bake.get("r01", {}).get("set_variant"):
            raise ValueError(f"Story bake needs its set_variant: {job['id']}")
        frames = selected_frames(job, len(bake["frames"]))
        key = scope_key(job, bake)
        group = coverage.setdefault(key, {"frames": [], "bake": job["bake"], "length": len(bake["frames"])})
        if group["bake"] != job["bake"]:
            raise ValueError(f"One scope cannot mix separate bake files: {key}")
        group["frames"].extend(frames)
    for proof, group in coverage.items():
        frames = group["frames"]
        if len(frames) != len(set(frames)):
            raise ValueError(f"Overlapping jobs in {proof}")
        if config.get("assemble", False) and sorted(frames) != list(range(1, group["length"] + 1)):
            raise ValueError(f"Assembled proof {proof} must cover its whole bake exactly once")
    if config.get("assemble", False) and any(job.get("frame_list") is not None for job in jobs):
        raise ValueError("Still-frame jobs are not video shards; set assemble=false")
    if config.get("assembly_kind", "proofs") not in ("proofs", "story"):
        raise ValueError("assembly_kind must be proofs or story")
    if config.get("assembly_kind") == "story" and config.get("assemble", False):
        expected_count = config.get("expected_total_frames")
        if not isinstance(expected_count, int) or expected_count < 1:
            raise ValueError("Story assembly needs its explicit expected_total_frames")
        ranges = []
        for group in coverage.values():
            r01 = bakes[group["bake"]].get("r01", {})
            first = r01.get("source_in_frame")
            if not isinstance(first, int) or first < 0:
                raise ValueError("Story assembly needs source_in_frame for every bake")
            end = first + group["length"]
            if r01.get("source_out_frame_exclusive", end) != end:
                raise ValueError("Story bake length differs from its declared timeline interval")
            ranges.append((first, end))
        cursor = 0
        for first, end in sorted(ranges):
            if first != cursor:
                raise ValueError(f"Story timeline has a gap/overlap at frame {cursor}")
            cursor = end
        if cursor != expected_count:
            raise ValueError(f"Story covers {cursor} frames, expected {expected_count}")
    return config, bakes


def verify_author(author_root):
    author_root = Path(author_root).resolve()
    lock_path = ROOT / "production/author_source_lock.json"
    lock = json.loads(lock_path.read_text(encoding="utf-8"))
    if lock["author_pin"] != AUTHOR_PIN:
        raise ValueError("Unexpected author source pin")
    for relative, expected in lock["files"].items():
        if digest(author_root / relative) != expected:
            raise ValueError(f"Author code does not match recovered source: {relative}")
    actual_pin = None
    if (author_root / ".git").exists():
        actual_pin = subprocess.check_output(["git", "-C", str(author_root), "rev-parse", "HEAD"], text=True).strip()
        if actual_pin != AUTHOR_PIN:
            raise ValueError(f"Author checkout is at {actual_pin}, expected {AUTHOR_PIN}")
    return {"pin": AUTHOR_PIN, "git_head": actual_pin,
            "verification": "git_and_code_hashes" if actual_pin else "recovered_code_hashes",
            "code_files_verified": len(lock["files"]), "lock_sha256": digest(lock_path)}


def collect_render_inputs():
    """One immutable workspace snapshot per planning/validation phase."""
    inputs = {}
    for folder in ("scene", "assets", "graphics"):
        path = ROOT / folder
        if not path.exists():
            continue
        for file in sorted(path.rglob("*")):
            if file.is_file() and "__pycache__" not in file.parts:
                inputs[str(file.relative_to(ROOT))] = digest(file)
    # These are existing EP01 asset bytes reused by the R01 breakfast set.
    # Include their real hashes, rather than only hashing files under R01.
    reused_root = ROOT.parent / "ep01_gravity/assets"
    registry = json.loads((reused_root / "acquisition_registry.json").read_text(encoding="utf-8"))
    for role in ("chair", "table", "cup"):
        asset = registry["assets"][role]
        file = reused_root / asset["file"]
        actual = digest(file)
        if actual != asset["sha256"]:
            raise ValueError(f"Reused source asset mismatch: {file}")
        inputs["../ep01_gravity/assets/" + asset["file"]] = actual
    return inputs


def render_identity(config, job, author_receipt, *, input_snapshot=None):
    # The caller may reuse a freshly verified snapshot inside ONE operation.
    # Never persist this dictionary across changes or independent invocations.
    inputs = collect_render_inputs() if input_snapshot is None else input_snapshot
    settings = {key: job.get(key, config.get(key, default)) for key, default in
                (("resolution", "540x960"), ("samples", 16), ("quality", "preview"), ("dof", 0), ("blur", 0),
                 ("render_profile", "author_final"))}
    if settings["render_profile"] not in ("author_final", "screen_trace_off", "shadow_budget_1_6"):
        raise ValueError("Unknown native render profile")
    if settings["render_profile"] != "author_final" and settings["quality"] != "final":
        raise ValueError("Native render profile experiments require author final quality")
    identity = {"task_id": config["task_id"], "proof": job["proof"], "fps": config["fps"],
                "author_pin": author_receipt["pin"], "author_code_lock": author_receipt["lock_sha256"],
                "bake_sha256": job["bake_sha256"], "render_inputs": inputs, "settings": settings}
    if job["proof"] == "story":
        metadata = json.loads(project_path(job["bake"]).read_text(encoding="utf-8"))["r01"]
        identity.update(shot_id=metadata["shot_id"], set_variant=metadata["set_variant"])
    if job.get("render_variant"):
        identity["render_variant"] = job["render_variant"]
    return canonical_digest(identity), identity, settings
