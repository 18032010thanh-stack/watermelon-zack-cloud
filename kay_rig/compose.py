"""Stack Blender renders at native Kay V5 dimensions and verify the media."""

import argparse
import hashlib
import json
from pathlib import Path
import subprocess

FPS = 60
LANES = ("madness", "obsession", "discipline", "motivation")
STILLS = (1, 46, 87, 143, 181, 224)
LAYOUT = (
    "color=c=0x0a0b0c:s=1080x2:r=60,format=rgb24,split=3[g0][g1][g2];"
    "[0:v][1:v][g0][2:v][g1][3:v][g2][4:v][5:v]vstack=inputs=9:shortest=1[out]"
)


def run(command):
    return subprocess.run(command, check=True, text=True, stdout=subprocess.PIPE).stdout


def render_paths(root, frame=None):
    path = "frame-%04d.png" if frame is None else f"still-{frame:03d}.png"
    return [root / "header.png", *(root / lane / path for lane in LANES), root / "footer.png"]


def stack(paths, dest, frame=None, frames=None):
    cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-filter_complex_threads", "2"]
    for index, path in enumerate(paths):
        if frame is None:
            cmd += ["-framerate", str(FPS), "-threads", "2"]
            if index in (0, len(paths)-1):
                cmd += ["-loop", "1"]
        cmd += ["-i", str(path)]
    cmd += ["-filter_complex", LAYOUT, "-map", "[out]"]
    if frame is not None:
        cmd += ["-frames:v", "1", "-threads", "2"]
    else:
        cmd += [
            "-frames:v", str(frames), "-an", "-c:v", "libx264", "-preset", "fast", "-crf", "17",
            "-threads", "4", "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-video_track_timescale", "60000",
        ]
    run([*cmd, str(dest)])


def inspect_clip(clip, expected_frames):
    report = json.loads(run([
        "ffprobe", "-v", "error", "-show_streams", "-show_frames",
        "-show_entries", "stream=codec_type,codec_name,width,height,r_frame_rate,pix_fmt,nb_frames,time_base:frame=pts",
        "-of", "json", str(clip),
    ]))
    streams = report["streams"]
    if len(streams) != 1:
        raise RuntimeError("Expected one silent video stream")
    stream = streams[0]
    checks = {
        "width": 1080, "height": 1920, "r_frame_rate": "60/1", "pix_fmt": "yuv420p",
        "codec_name": "h264", "nb_frames": str(expected_frames), "time_base": "1/60000",
    }
    if any(stream[key] != value for key, value in checks.items()):
        raise RuntimeError(f"Unexpected media metadata: {stream}")
    ticks = [int(frame["pts"]) for frame in report["frames"]]
    if ticks != list(range(0, expected_frames * 1000, 1000)):
        raise RuntimeError("Timeline is incomplete or irregular")
    run(["ffmpeg", "-v", "error", "-xerror", "-threads", "2", "-i", str(clip), "-f", "null", "-"])
    stream["verified_frames"] = len(ticks)
    stream["duration_s"] = len(ticks) / FPS
    return stream


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("render_root", type=Path)
    parser.add_argument("deliverable", type=Path)
    parser.add_argument("--stills-only", action="store_true")
    args = parser.parse_args()
    source, out = args.render_root, args.deliverable
    out.mkdir(parents=True, exist_ok=True)
    for frame in STILLS:
        stack(render_paths(source, frame), out / f"Kay_V5_P1_{frame:03d}.png", frame=frame)
    if args.stills_only:
        return
    qa = json.loads((source / "rig-qa.json").read_text())
    expected = set(qa["frames"].values())
    if len(expected) != 1:
        raise RuntimeError("Lane timelines disagree")
    frame_count = expected.pop()
    for lane in LANES:
        files = source.joinpath(lane).glob("frame-*.png")
        if sorted(file.name for file in files) != [f"frame-{i:04d}.png" for i in range(1, frame_count+1)]:
            raise RuntimeError(f"{lane} has a missing or duplicated PNG frame")
    clip = out / "Kay_V5_P1.mp4"
    stack(render_paths(source), clip, frames=frame_count)
    media = inspect_clip(clip, frame_count)
    for name in ("Kay_V5_P1.blend", "rig-qa.json", "blender-render.log"):
        path = source / name
        if path.is_file():
            out.joinpath(name).write_bytes(path.read_bytes())
    files = {}
    for path in sorted(out.iterdir()):
        if path.is_file() and path.name != "manifest.json":
            with path.open("rb") as stream:
                digest = hashlib.file_digest(stream, "sha256").hexdigest()
            files[path.name] = {"bytes": path.stat().st_size, "sha256": digest}
    manifest = {"commit": qa["commit"], "run": qa["run"], "blender": qa["blender"], "video": media, "files": files}
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"Verified {frame_count} decoded, continuous frames at 1080×1920/60 fps.", flush=True)


if __name__ == "__main__":
    main()
