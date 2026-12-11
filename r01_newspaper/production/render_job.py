"""Render one explicit R01 proof scope with the pinned author and V10 runtime."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import time

from common import ROOT, digest, load_config, project_path, render_identity, selected_frames, set_module_name, verify_author


def run(command, log=None):
    command = [str(value) for value in command]
    print("RUN", " ".join(command), flush=True)
    if log is None:
        subprocess.run(command, check=True)
        return
    with Path(log).open("w", encoding="utf-8") as file:
        process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1)
        for line in process.stdout:
            file.write(line)
            file.flush()
            print(line, end="", flush=True)
        if process.wait():
            raise subprocess.CalledProcessError(process.returncode, command)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config")
    parser.add_argument("--job", required=True)
    parser.add_argument("--author-root", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--blender", default="blender")
    args = parser.parse_args()
    config, bakes = load_config(args.config)
    job = next(job for job in config["jobs"] if job["id"] == args.job)
    expected = selected_frames(job, len(bakes[job["bake"]]["frames"]))
    author = args.author_root.resolve()
    author_receipt = verify_author(author)
    identity, identity_inputs, settings = render_identity(config, job, author_receipt)
    output = args.out.resolve()
    frames_dir, proof_dir = output / "frames", output / "proof"
    frames_dir.mkdir(parents=True, exist_ok=True)
    proof_dir.mkdir(parents=True, exist_ok=True)
    command = [args.blender, "-b", "--factory-startup", "-t", "4", "--python-exit-code", "1",
               "--python", ROOT / "scene/render_r01.py", "--",
               "--author-root", author, "--proof", job["proof"], "--bake", project_path(job["bake"]),
               "--outdir", frames_dir, "--res", settings["resolution"], "--samples", settings["samples"],
               "--quality", settings["quality"], "--dof", settings["dof"], "--blur", settings["blur"],
               "--render-profile", settings["render_profile"]]
    if job.get("frame_list") is not None:
        command += ["--frame-list", ",".join(str(frame) for frame in expected)]
    else:
        command += ["--frames", f"{expected[0]}-{expected[-1]}"]
    if shutil.which("xvfb-run"):
        command = ["xvfb-run", "-a"] + command
    started = time.monotonic()
    run(command, output / "render.log")
    render_seconds = time.monotonic() - started
    actual = sorted(int(path.stem) for path in frames_dir.glob("*.png") if path.stem.isdigit())
    if actual != expected:
        raise RuntimeError(f"Frame coverage mismatch: expected {expected}, found {actual}")
    from PIL import Image
    dimensions = tuple(int(value) for value in settings["resolution"].split("x"))
    for frame in actual:
        with Image.open(frames_dir / f"{frame:04d}.png") as image:
            if image.size != dimensions:
                raise RuntimeError(f"Wrong frame size: {frame}: {image.size}")
            image.verify()
    render_receipt = json.loads((frames_dir / "r01_render_receipt.json").read_text(encoding="utf-8"))
    if render_receipt["frames_rendered"] != expected or render_receipt["bake_sha256"] != job["bake_sha256"]:
        raise RuntimeError("Renderer receipt does not match the requested scope")
    if render_receipt.get("render_profile") != settings["render_profile"]:
        raise RuntimeError("Renderer receipt belongs to a different native render profile")
    sets_file = ROOT / "scene" / (set_module_name(job["proof"]) + ".py")
    if render_receipt["wrapper_sha256"] != digest(ROOT / "scene/render_r01.py") or render_receipt["sets_sha256"] != digest(sets_file):
        raise RuntimeError("Renderer receipt belongs to a different scene/wrapper revision")
    if job["proof"] == "story" and render_receipt.get("shot_id") != bakes[job["bake"]]["r01"]["shot_id"]:
        raise RuntimeError("Renderer receipt belongs to a different story shot")
    if os.environ.get("GITHUB_ACTIONS") == "true" and render_receipt["blender_version"] != "5.0.1":
        raise RuntimeError("GitHub R01 proofs require the verified V10 Blender 5.0.1 runtime")
    proof_frames = {actual[0], actual[len(actual) // 2], actual[-1]}
    proof_frames.update(int(value) for value in job.get("proof_frames", []) if int(value) in actual)
    for frame in sorted(proof_frames):
        shutil.copy2(frames_dir / f"{frame:04d}.png", proof_dir / f"{frame:04d}.png")
    for name in ("r01_render_receipt.json", "frame_receipts.jsonl", "render_progress.json"):
        shutil.copy2(frames_dir / name, output / name)
    video = None
    if job.get("frame_list") is None:
        video = output / f"{job['id']}.mp4"
        run(["ffmpeg", "-hide_banner", "-loglevel", "warning", "-y", "-framerate", config["fps"],
             "-start_number", actual[0], "-i", frames_dir / "%04d.png", "-frames:v", len(actual),
             "-an", "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p",
             "-movflags", "+faststart", video])
        run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-i", video, "-f", "null", "-"])
        probe = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(video)]))
        stream = next(stream for stream in probe["streams"] if stream["codec_type"] == "video")
        if int(stream["nb_frames"]) != len(actual) or stream["r_frame_rate"] != "30/1":
            raise RuntimeError("Encoded proof frame count or FPS mismatch")
        (output / "ffprobe.json").write_text(json.dumps(probe, indent=2) + "\n", encoding="utf-8")
    receipt = {
        "task_id": config["task_id"], "phase": config.get("phase", "proof"), "proof": job["proof"], "job": job,
        "shot_id": render_receipt.get("shot_id"), "set_variant": render_receipt.get("set_variant"),
        "repo_head": os.environ.get("GITHUB_SHA"), "run_id": os.environ.get("GITHUB_RUN_ID"),
        "run_attempt": os.environ.get("GITHUB_RUN_ATTEMPT"), "author_source": author_receipt,
        "render_identity": identity, "identity_inputs": identity_inputs,
        "bake_sha256": job["bake_sha256"], "frames": actual, "frame_count": len(actual),
        "fps": config["fps"], "resolution": settings["resolution"],
        "render_profile": settings["render_profile"],
        "render_profile_settings": render_receipt["render_profile_settings"],
        "render_wall_seconds": round(render_seconds, 3), "visual_status": "NOT_REVIEWED",
        "video": video.name if video else None, "video_sha256": digest(video) if video else None,
        "proof_frames": sorted(proof_frames), "blender_version": render_receipt["blender_version"],
        "audio_status": "SILENT_MOTION_PROOF" if video else "NOT_APPLICABLE_STILL_IMAGES",
        "subtitles_status": "NOT_ADDED_TO_PROOF",
    }
    (output / "receipt.json").write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if video and not config.get("keep_frames", False):
        shutil.rmtree(frames_dir)
    print(json.dumps({key: receipt[key] for key in ("task_id", "proof", "frame_count", "fps", "resolution", "render_identity", "visual_status")}), flush=True)


if __name__ == "__main__":
    main()
