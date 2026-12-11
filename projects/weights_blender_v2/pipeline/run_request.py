#!/usr/bin/env python3
"""Execute and verify one explicit Blender task; never dispatches or approves art."""
from __future__ import annotations

import argparse
import binascii
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import shutil
import struct
import subprocess
import time
import zlib

SOURCE_FRAME_COUNT = 26754
BLENDER_VERSION = "5.0.1"


def sha(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for b in iter(lambda: f.read(1024*1024), b""):
            h.update(b)
    return h.hexdigest()


def write(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False)+"\n", encoding="utf-8")


def now():
    return dt.datetime.now(dt.timezone.utc).isoformat()


def load_request(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if data.get("schema_version") != 1:
        raise ValueError("Unsupported request schema")
    if data.get("engine") != "CYCLES":
        raise ValueError("This verified CPU adapter requires CYCLES")
    if data.get("fps") != 30:
        raise ValueError("The source is 30 fps")
    width, height = data["resolution"]
    if not all(isinstance(x, int) and 64 <= x <= 4096 for x in (width, height)):
        raise ValueError("Invalid requested resolution")
    if width*9 != height*16:
        raise ValueError("Preserve source 16:9 aspect ratio")
    if data.get("ai_images_allowed") is not False:
        raise ValueError("This project explicitly forbids AI images")
    if data.get("source_video_as_render_input") is not False:
        raise ValueError("Source footage may not substitute for a reconstructed render")
    if not 1 <= data.get("max_parallel", 1) <= 4:
        raise ValueError("Explicit task parallelism must be between 1 and 4")
    if not 1 <= data.get("samples", 16) <= 1024:
        raise ValueError("Invalid sample count")
    if not re.fullmatch(r"[a-zA-Z0-9_.-]+", data["request_id"]):
        raise ValueError("Unsafe request id")
    tasks = data["tasks"]
    if not isinstance(tasks, list) or not 1 <= len(tasks) <= 64:
        raise ValueError("A request needs 1 to 64 explicit tasks")
    ids, covered = set(), set()
    for task in tasks:
        if not re.fullmatch(r"[a-zA-Z0-9_.-]+", task["id"]) or task["id"] in ids:
            raise ValueError("Task id is invalid or duplicated")
        ids.add(task["id"])
        if not re.fullmatch(r"[a-zA-Z0-9_.-]+", task["shot"]):
            raise ValueError("Unsafe shot id")
        if ("frames" in task) == ("range" in task):
            raise ValueError("Declare frames OR range, never both")
        if "range" in task:
            first, end = task["range"]
            if not isinstance(first, int) or not isinstance(end, int) or first >= end:
                raise ValueError("Range must be nonempty [first,end)")
            frames = list(range(first, end))
        else:
            frames = task["frames"]
            if not frames or frames != sorted(set(frames)):
                raise ValueError("Still frame IDs must be sorted and unique")
        if not all(isinstance(f, int) and 0 <= f < SOURCE_FRAME_COUNT for f in frames):
            raise ValueError("Frame outside source timeline")
        if covered.intersection(frames):
            raise ValueError("Request tasks overlap on the source timeline")
        covered.update(frames)
        task["resolved_frames"] = frames
    return data


def png_record(path, expected_size):
    """Validate every PNG chunk CRC and decompress all actual scanlines."""
    raw = Path(path).read_bytes()
    if raw[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError(f"Not PNG: {path}")
    at, idat, info, ended = 8, bytearray(), None, False
    while at < len(raw):
        if at+12 > len(raw):
            raise ValueError("Truncated PNG chunk")
        length = struct.unpack(">I", raw[at:at+4])[0]
        kind = raw[at+4:at+8]
        payload = raw[at+8:at+8+length]
        crc_end = at+12+length
        if crc_end > len(raw):
            raise ValueError("Truncated PNG payload")
        given = struct.unpack(">I", raw[at+8+length:crc_end])[0]
        if binascii.crc32(kind+payload) & 0xffffffff != given:
            raise ValueError(f"PNG CRC mismatch: {path} {kind}")
        if kind == b"IHDR":
            info = struct.unpack(">IIBBBBB", payload)
        elif kind == b"IDAT":
            idat.extend(payload)
        elif kind == b"IEND":
            ended = True
            if crc_end != len(raw):
                raise ValueError("Unexpected bytes following PNG IEND")
        at = crc_end
    if not ended or info is None:
        raise ValueError("Incomplete PNG")
    w,h,bits,color,compression,filter_method,interlace = info
    if (w,h) != tuple(expected_size) or bits != 8 or color not in (2,6) or interlace != 0:
        raise ValueError(f"Unexpected PNG layout {info}")
    channels = 3 if color == 2 else 4
    pixels = zlib.decompress(idat)
    if len(pixels) != h*(1+w*channels):
        raise ValueError("Decoded PNG byte count mismatch")
    return {"file": Path(path).name, "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
            "width": w, "height": h, "png_crc_and_inflate_pass": True}


def run_logged(command, log):
    log.parent.mkdir(parents=True, exist_ok=True)
    with log.open("w", encoding="utf-8") as f:
        process = subprocess.Popen([str(x) for x in command], stdout=subprocess.PIPE,
                                   stderr=subprocess.STDOUT, text=True, bufsize=1)
        for line in process.stdout:
            print(line, end="", flush=True)
            f.write(line)
        code = process.wait()
    if code:
        raise subprocess.CalledProcessError(code, command)


def compare_native_png(reference, replay, expected_size):
    """Compare decoded RGB bytes, with no Pillow or image-generation dependency."""
    records = [png_record(p, expected_size) for p in (reference, replay)]
    buffers = []
    for path in (reference, replay):
        raw = subprocess.check_output([
            "ffmpeg", "-v", "error", "-i", str(path), "-frames:v", "1",
            "-f", "rawvideo", "-pix_fmt", "rgb24", "-",
        ])
        if len(raw) != expected_size[0]*expected_size[1]*3:
            raise RuntimeError("Native comparison decoded an unexpected pixel count")
        buffers.append(raw)
    differences = bytearray(abs(a-b) for a, b in zip(*buffers))
    maximum = max(differences)
    mean = sum(differences)/len(differences)
    pixel_count = len(differences)//3
    channel_triplets = (differences[0::3], differences[1::3], differences[2::3])
    changed_pixels = sum(bool(a or b or c) for a,b,c in zip(*channel_triplets))
    pixels_over_8 = sum(a > 8 or b > 8 or c > 8 for a,b,c in zip(*channel_triplets))
    over_8_percent = 100*pixels_over_8/pixel_count
    # A verified opening F225 replay had exact transforms/bar controls but
    # max=90 at sparse antialiased edges: mean=.008706959, 636/921600 pixels
    # changed. Therefore max alone is diagnostic, not an acceptance gate.
    # Both average error and affected image area remain tightly bounded.
    passed = mean <= .02 and over_8_percent <= .10
    return {
        "status": "PASS" if passed else "FAIL",
        "reference": records[0], "replay": records[1],
        "comparison_space": "decoded RGB 8-bit channel values",
        "max_abs_error_8bit": maximum,
        "mean_abs_error_8bit": mean,
        "pixel_identical": maximum == 0,
        "comparison_result": ("EXACT_MATCH" if maximum == 0 else
                              "TOLERATED_SPARSE_DIFFERENCE" if passed else "FAIL"),
        "changed_pixels": changed_pixels,
        "total_pixels": pixel_count,
        "pixels_with_channel_error_over_8": pixels_over_8,
        "pixels_with_channel_error_over_8_percent": over_8_percent,
        "changed_channel_percent": 100*sum(d != 0 for d in differences)/len(differences),
        "channels_over_8_percent": 100*sum(d > 8 for d in differences)/len(differences),
        "limits": {"mean_abs_error_8bit": .02,
                   "pixels_with_channel_error_over_8_percent": .10,
                   "max_abs_error_8bit": "reported, not gated independently"},
        "tolerance_basis": "Sparse edge differences observed in a native opening replay with exact transform and bar-control checks; this is not a pixel-identical claim",
        "scope": "One requested boundary frame; does not certify every baked frame or visual fidelity",
        "visual_approved": False,
    }


def run_task(project, request_path, task_id):
    request = load_request(request_path)
    task = next((t for t in request["tasks"] if t["id"] == task_id), None)
    if task is None:
        raise ValueError("Unknown task")
    project = Path(project).resolve()
    out = project/"output"/task_id
    out.mkdir(parents=True, exist_ok=True)
    version = subprocess.check_output(["blender", "--version"], text=True).splitlines()[0]
    if not re.fullmatch(r"Blender 5\.0\.1(?:\s.*)?", version):
        raise ValueError(f"Wrong production runtime: {version}")
    frames = task["resolved_frames"]
    files = {}
    for sub in ("assets", "shots"):
        if (project/sub).exists():
            for file in sorted((project/sub).rglob("*")):
                if file.is_file() and "__pycache__" not in file.parts:
                    files[str(file.relative_to(project))] = sha(file)
    files["main.py"] = sha(project/"main.py")
    files["production_request.json"] = sha(request_path)
    files["pipeline/run_request.py"] = sha(Path(__file__))
    files["pipeline/native_replay.py"] = sha(project/"pipeline/native_replay.py")
    files["pipeline/setup_runtime.sh"] = sha(project/"pipeline/setup_runtime.sh")
    files["pipeline/configure_apt_mirror.py"] = sha(project/"pipeline/configure_apt_mirror.py")
    files["pipeline/vendor/render_control_v10/SOURCE_LOCK.json"] = sha(project/"pipeline/vendor/render_control_v10/SOURCE_LOCK.json")
    gh_keys = ("GITHUB_REPOSITORY", "GITHUB_REF", "GITHUB_SHA", "GITHUB_RUN_ID", "GITHUB_RUN_ATTEMPT", "GITHUB_JOB", "RUNNER_OS", "RUNNER_ARCH", "ImageOS", "ImageVersion")
    environment = {"recorded_at": now(), "blender": version, "python": platform.python_version(),
                   "cpu_count": os.cpu_count(), "platform": platform.platform(),
                   "disk_free_before": shutil.disk_usage(out).free,
                   "github": {k:os.environ.get(k) for k in gh_keys}, "inputs": files}
    write(out/"environment.json", environment)
    if environment["disk_free_before"] < 2*1024**3:
        raise RuntimeError("Insufficient disk space for the current render task")
    render_receipt = out/"blender_receipt.json"
    command = ["blender", "--background", "--factory-startup", "--python-exit-code", "1", "-t", "4",
               "--python", project/"main.py", "--", "--shot", task["shot"],
               "--output", out/"frames", "--resolution", "x".join(map(str,request["resolution"])),
               "--samples", str(request["samples"]), "--engine", request["engine"],
               "--receipt", render_receipt, "--save-blend", out/"scene.blend"]
    if "range" in task:
        command.extend(["--frames", ":".join(map(str,task["range"]))])
    else:
        command.extend(["--frame-list", ",".join(map(str,frames))])
    start = time.monotonic()
    run_logged(command, out/"render.log")
    elapsed = time.monotonic()-start
    actual = sorted((out/"frames").glob("*.png"))
    expected = [f"F{f:06d}.png" for f in frames]
    if [p.name for p in actual] != expected:
        raise RuntimeError("Missing, duplicate, stale or unexpected rendered frame IDs")
    image_records = [png_record(p, request["resolution"]) for p in actual]
    if not render_receipt.is_file() or not (out/"scene.blend").is_file():
        raise RuntimeError("Renderer must preserve its actual scene and receipt")
    renderer = json.loads(render_receipt.read_text())
    required = {"engine": request["engine"], "fps":30, "resolution":request["resolution"],
                "rendered_frames": frames, "ai_images_used":False}
    for key, expected_value in required.items():
        if renderer.get(key) != expected_value:
            raise RuntimeError(f"Renderer receipt mismatch for {key}")
    if renderer.get("external_image_files") != []:
        raise RuntimeError("This geometry-only request expects no external image texture files")
    native_dir = out/"native_replay"
    native_dir.mkdir(exist_ok=True)
    native_frames = list(dict.fromkeys([frames[0], frames[-1]])) if "range" in task else [frames[-1]]
    native_start = time.monotonic()
    native_checks = []
    for native_frame in native_frames:
        native_png = native_dir/f"F{native_frame:06d}_native.png"
        native_receipt = native_dir/f"F{native_frame:06d}_receipt.json"
        frame_start = time.monotonic()
        run_logged([
            "blender", "--background", "--disable-autoexec", out/"scene.blend",
            "--python-exit-code", "1", "-t", "4", "--python", project/"pipeline/native_replay.py",
            "--", "--source-frame", str(native_frame), "--output", native_png,
            "--receipt", native_receipt,
        ], native_dir/f"F{native_frame:06d}_render.log")
        check = compare_native_png(out/"frames"/f"F{native_frame:06d}.png", native_png, request["resolution"])
        check.update({"source_frame": native_frame, "blender_frame": native_frame+1,
                      "fresh_process": True, "render_wall_seconds": time.monotonic()-frame_start,
                      "render_receipt_sha256": sha(native_receipt)})
        native_checks.append(check)
    native = {"status": "PASS" if all(c["status"] == "PASS" for c in native_checks) else "FAIL",
              "source_frames": native_frames, "checks": native_checks,
              "render_wall_seconds": time.monotonic()-native_start,
              "scope": "First and last frame for a motion range; last frame for a still task. Intermediate frames and visual fidelity require separate review",
              "visual_approved": False}
    write(native_dir/"comparison.json", native)
    contiguous = frames == list(range(frames[0], frames[-1]+1))
    video_record = None
    if contiguous and len(frames) > 1:
        video = out/"preview_silent.mp4"
        run_logged(["ffmpeg", "-hide_banner", "-y", "-framerate", "30", "-start_number", str(frames[0]),
                    "-i", out/"frames/F%06d.png", "-frames:v", str(len(frames)), "-an",
                    "-c:v", "libx264", "-crf", "17", "-preset", "medium", "-pix_fmt", "yuv420p",
                    "-movflags", "+faststart", video], out/"encode.log")
        subprocess.run(["ffmpeg", "-v", "error", "-xerror", "-i", str(video), "-f", "null", "-"], check=True)
        probe = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0", "-show_streams", "-of", "json", str(video)], text=True))["streams"][0]
        if (int(probe["nb_read_frames"]) != len(frames) or probe["avg_frame_rate"] != "30/1"
                or [probe["width"], probe["height"]] != request["resolution"]):
            raise RuntimeError("Encoded video has wrong frame count or FPS")
        video_record = {"file":video.name, "sha256":sha(video), "bytes":video.stat().st_size,
                        "decoded_frame_count":int(probe["nb_read_frames"]), "fps":probe["avg_frame_rate"], "decode_pass":True}
    result = {"schema_version":1, "request_id":request["request_id"], "task_id":task_id, "shot":task["shot"],
              "recorded_at":now(), "source_frames":frames, "fps":30, "resolution":request["resolution"],
              "technical_validation":native["status"], "render_wall_seconds":elapsed, "rendered_count":len(frames),
              "blender":version, "engine":request["engine"], "inputs":files, "frames":image_records,
              "scene_sha256":sha(out/"scene.blend"), "renderer_receipt_sha256":sha(render_receipt),
              "video":video_record, "native_replay":native, "ai_images_used":False, "source_audio_included":False,
              "qa":{"round_1_reference_visual":"PENDING", "round_2_motion_contact":"PENDING",
                    "round_3_assembly_english_audio":"PENDING"}, "visual_approved":False, "full_film_complete":False}
    write(out/"task_receipt.json", result)
    print(json.dumps({"task":task_id, "frames":len(frames), "technical_validation":native["status"], "visual_approved":False}))
    if native["status"] != "PASS":
        raise RuntimeError("Saved .blend boundary-frame replay differs from the procedural render; see native_replay/comparison.json")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    plan = sub.add_parser("plan")
    plan.add_argument("--request", type=Path, required=True)
    plan.add_argument("--github-output", type=Path)
    render = sub.add_parser("run")
    render.add_argument("--request", type=Path, required=True)
    render.add_argument("--project", type=Path, required=True)
    render.add_argument("--task", required=True)
    artifact = sub.add_parser("artifact")
    artifact.add_argument("--project", type=Path, required=True)
    artifact.add_argument("--task", required=True)
    args = parser.parse_args()
    if args.command == "plan":
        request = load_request(args.request)
        matrix = {"include":[{"id":t["id"]} for t in request["tasks"]]}
        if args.github_output:
            with args.github_output.open("a") as f:
                f.write("matrix="+json.dumps(matrix,separators=(",",":"))+"\n")
                f.write("max_parallel="+str(request["max_parallel"])+"\n")
        print(json.dumps({"request_id":request["request_id"], "matrix":matrix, "max_parallel":request["max_parallel"]}))
    elif args.command == "run":
        run_task(args.project, args.request, args.task)
    else:
        digest = os.environ.get("MEDIA_ARTIFACT_DIGEST", "").removeprefix("sha256:")
        identifier = os.environ.get("MEDIA_ARTIFACT_ID", "")
        if not identifier.isdigit() or not re.fullmatch(r"[0-9a-fA-F]{64}",digest):
            raise RuntimeError("Upload did not return a verified artifact identity")
        out = args.project.resolve()/"output"/args.task
        write(out/"delivery_receipt.json", {"artifact_id":int(identifier), "digest":"sha256:"+digest.lower(),
              "artifact_url":os.environ.get("MEDIA_ARTIFACT_URL"), "github_run_id":os.environ.get("GITHUB_RUN_ID"),
              "github_attempt":os.environ.get("GITHUB_RUN_ATTEMPT"), "head_sha":os.environ.get("GITHUB_SHA"),
              "task_receipt_sha256":sha(out/"task_receipt.json"), "local_archive_verified":False, "visual_approved":False})


if __name__ == "__main__":
    main()
