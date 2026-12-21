"""Stack Blender renders at native Kay V5 dimensions and verify the media."""

import argparse
import hashlib
import json
from pathlib import Path
import subprocess

from v5_layout import COLORS, HEADER_SHA, Layout, NAMES

FPS = 60
LANES = tuple(name.lower() for name in NAMES)


def run(command):
    return subprocess.run(command, check=True, text=True, stdout=subprocess.PIPE).stdout


def assemble(source, out, qa, stem, stills_only):
    profiles = json.loads(Path(__file__).with_name("profiles.json").read_text())
    for name, color in zip(NAMES, COLORS):
        if profiles[name.title()]["color"] != color:
            raise ValueError(f"Unapproved change to the V5 palette for {name}")
    layout = Layout()
    total = qa["frames"]["Madness"]
    frames = qa["stills"] if stills_only else range(1, total+1)
    encoder = None
    if not stills_only:
        command = [
            "ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "rawvideo",
            "-pixel_format", "rgb24", "-video_size", "1080x1920", "-framerate", str(FPS),
            "-i", "pipe:0", "-an", "-c:v", "libx264", "-preset", "fast", "-crf", "16",
            "-threads", "4", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
            "-video_track_timescale", "60000", str(out / f"{stem}.mp4")
        ]
        encoder = subprocess.Popen(command, stdin=subprocess.PIPE)
    try:
        for frame in frames:
            paths = [source / lane / f"frame-{frame:04d}.png" for lane in LANES]
            axles = [qa["axle_px"][name.title()][frame-1] for name in NAMES]
            image = layout.frame(paths, axles)
            if frame in qa["stills"]:
                image.save(out / f"{stem}_{frame:03d}.png")
            if encoder:
                encoder.stdin.write(image.tobytes())
    finally:
        if encoder:
            encoder.stdin.close()
            if encoder.wait():
                raise RuntimeError("FFmpeg encoding failed")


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
    qa = json.loads((source / "rig-qa.json").read_text())
    stem = "Kay_V5_" + qa["performance"]
    if args.stills_only:
        assemble(source, out, qa, stem, True)
        return
    expected = set(qa["frames"].values())
    if len(expected) != 1:
        raise RuntimeError("Lane timelines disagree")
    frame_count = expected.pop()
    for lane in LANES:
        files = source.joinpath(lane).glob("frame-*.png")
        if sorted(file.name for file in files) != [f"frame-{i:04d}.png" for i in range(1, frame_count+1)]:
            raise RuntimeError(f"{lane} has a missing or duplicated PNG frame")
    clip = out / f"{stem}.mp4"
    assemble(source, out, qa, stem, False)
    media = inspect_clip(clip, frame_count)
    for name in (f"{stem}.blend", "rig-qa.json", "blender-render.log"):
        path = source / name
        if path.is_file():
            out.joinpath(name).write_bytes(path.read_bytes())
    files = {}
    for path in sorted(out.iterdir()):
        if path.is_file() and path.name != "manifest.json":
            with path.open("rb") as stream:
                digest = hashlib.file_digest(stream, "sha256").hexdigest()
            files[path.name] = {"bytes": path.stat().st_size, "sha256": digest}
    manifest = {"header_sha256": HEADER_SHA, "commit": qa["commit"], "run": qa["run"], "blender": qa["blender"], "video": media, "files": files}
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"Verified {frame_count} decoded, continuous frames at 1080×1920/60 fps.", flush=True)


if __name__ == "__main__":
    main()
