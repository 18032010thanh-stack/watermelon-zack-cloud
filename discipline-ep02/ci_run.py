#!/usr/bin/env python3
"""Run the new renderer, preserve partial results, and verify actual PNG bytes."""
import argparse
import datetime
import hashlib
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import time
from ci_contract import load_request, source_manifest

def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--request", type=Path, required=True)
    parser.add_argument("--shard", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    validated = load_request(args.request)
    expected_digest = os.environ.get("EXPECTED_REQUEST_SHA256")
    if expected_digest and validated["raw_sha256"] != expected_digest:
        raise ValueError("Request changed after matrix planning")
    cfg = validated["config"]
    matches = [s for s in validated["shards"] if s["id"] == args.shard]
    if len(matches) != 1:
        raise ValueError("Shard does not belong to the current request")
    shard = matches[0]
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=True)
    if list(out.glob("frame_*.png")):
        raise ValueError("Refuse pre-existing PNGs; avoid silently mixing attempts")
    receipt = {
        "schema_version": 1,
        "task_id": cfg["task_id"],
        "request_id": cfg["request_id"],
        "stage": cfg["stage"],
        "shard_id": shard["id"],
        "head_sha": os.environ.get("GITHUB_SHA"),
        "run_id": os.environ.get("GITHUB_RUN_ID"),
        "run_attempt": os.environ.get("GITHUB_RUN_ATTEMPT"),
        "job": os.environ.get("GITHUB_JOB"),
        "requested_frames": shard["frames"],
        "request_sha256": validated["raw_sha256"],
        "render_settings_sha256": validated["render_settings_sha256"],
        "source": source_manifest(args.request.parent, args.request),
        "width": cfg["width"], "height": cfg["height"], "fps": cfg["fps"],
        "started_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "status": "RUNNING", "media_decode": "NOT_RUN",
    }
    write_json(out / "receipt.json", receipt)
    renderer = (args.request.parent / "render.py").resolve()
    command = ["blender", "--background", "--python-exit-code", "1",
               "--python", str(renderer), "--", "--config", str(args.request.resolve()),
               "--width", str(cfg["width"]), "--output", str(out)]
    if shard["range"]:
        command += ["--start", str(shard["frames"][0]),
                    "--end-exclusive", str(shard["frames"][-1] + 1)]
    else:
        command += ["--frames", ",".join(map(str, shard["frames"]))]
    start = time.monotonic()
    with (out / "renderer.log").open("wb") as log:
        process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        for line in iter(process.stdout.readline, b""):
            log.write(line)
            log.flush()
            sys.stdout.buffer.write(line)
            sys.stdout.buffer.flush()
        returncode = process.wait()
    receipt["render_returncode"] = returncode
    receipt["render_wall_seconds"] = round(time.monotonic() - start, 3)
    expected_names = {f"frame_{f:06d}.png": f for f in shard["frames"]}
    actual = sorted(out.glob("*.png"))
    receipt["unexpected_pngs"] = [p.name for p in actual if p.name not in expected_names]
    found, invalid = [], []
    for name, frame in expected_names.items():
        p = out / name
        if not p.is_file():
            continue
        raw = p.read_bytes()
        try:
            if raw[:8] != b"\x89PNG\r\n\x1a\n" or raw[12:16] != b"IHDR":
                raise ValueError("Not a PNG with IHDR")
            width, height = struct.unpack(">II", raw[16:24])
            if (width, height) != (cfg["width"], cfg["height"]):
                raise ValueError(f"Raster mismatch: {width}x{height}")
            found.append({"frame": frame, "file": name, "bytes": len(raw),
                          "sha256": hashlib.sha256(raw).hexdigest()})
        except (ValueError, struct.error) as exc:
            invalid.append({"frame": frame, "file": name, "error": str(exc)})
    receipt["frames"] = found
    receipt["invalid_frames"] = invalid
    receipt["missing_frames"] = sorted(set(shard["frames"]) - {v["frame"] for v in found})
    receipt["actual_count"] = len(found)
    if found:
        concat = out / "decode_check.ffconcat"
        concat.write_text("ffconcat version 1.0\n" + "".join(
            f"file '{entry['file']}'\nduration {1 / cfg['fps']:.12f}\n" for entry in found),
            encoding="utf-8")
        with (out / "decode.log").open("wb") as log:
            decode = subprocess.run(["ffmpeg", "-v", "error", "-xerror", "-f", "concat",
                                     "-safe", "1", "-i", str(concat), "-f", "null", "-"],
                                    stdout=log, stderr=subprocess.STDOUT, check=False)
        receipt["media_decode"] = "PASS" if decode.returncode == 0 else "FAIL"
    success = (returncode == 0 and not receipt["missing_frames"]
               and not receipt["unexpected_pngs"] and not invalid and receipt["media_decode"] == "PASS")

    if success and (cfg["stage"] in {"preview","final"} or (cfg["stage"] == "recovery" and cfg.get("ops", {}).get("preview_patch") is True)):
        clip=out/("final.mp4" if cfg["stage"]=="final" else "preview.mp4")
        crf="14" if cfg["stage"]=="final" else "15"
        args2=["ffmpeg","-v","error","-y","-framerate","30","-start_number",str(shard["frames"][0]),"-i",str(out/"frame_%06d.png"),"-frames:v",str(len(found)),"-c:v","libx264","-preset","fast","-g","70","-keyint_min","70","-sc_threshold","0","-crf",crf,"-vf","scale=in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuv420p","-color_range","tv","-colorspace","bt709","-color_primaries","bt709","-color_trc","bt709","-bsf:v","h264_metadata=colour_primaries=1:transfer_characteristics=1:matrix_coefficients=1:video_full_range_flag=0","-movflags","+faststart+write_colr",str(clip)]
        subprocess.run(args2,check=True)
        probe=json.loads(subprocess.check_output(["ffprobe","-v","error","-count_frames","-select_streams","v:0","-show_streams","-of","json",str(clip)]))["streams"][0]
        assert int(probe["nb_read_frames"])==len(found) and probe["width"]==cfg["width"] and probe["height"]==cfg["height"] and probe["avg_frame_rate"]=="30/1"
        subprocess.run(["ffmpeg","-v","error","-xerror","-i",str(clip),"-f","null","-"],check=True)
        receipt["clip"]={"file":clip.name,"sha256":hashlib.sha256(clip.read_bytes()).hexdigest(),"bytes":clip.stat().st_size,"frames":len(found),"decode":"PASS"}
        # Keep proof frames and preserve all individual PNG hashes in receipt.
        # Each shard retains its verified encoded video, representative original PNGs and complete per-frame render hashes; no second lossy encode during final assembly.
        proofs={0,14,45,65,78,84,85,86,90,102,120,148,149,150,156,180,200,240,270,300,342,360,376,390,395,396,408,419,420,449,479,480,481,491,492,493,510,530,552,570,575,576,587,588,589,599,600,612,625,636,654,672,690,698,720,735,736,749,750,761,762,780,810,821,822,829,833,834,839,840,870,888,900,906,918,924,925,926,930,941,942,943,950,960,980,983,984,990,1000,1021,1025,1034,1045,1050,1065,1080,1090,1106}
        keep={found[0]["frame"],found[len(found)//2]["frame"],found[-1]["frame"]}
        if cfg["stage"]=="final":
            keep.update(proofs.intersection(shard["frames"]))
        for e in found:
            if e["frame"] not in keep:(out/e["file"]).unlink()
        receipt["retained_png_frames"]=sorted(keep)

    receipt["status"] = "TECHNICAL_PASS" if success else "FAILED_OR_PARTIAL"
    receipt["visual_approval"] = "NOT_ASSERTED"
    receipt["finished_at"] = datetime.datetime.now(datetime.timezone.utc).isoformat()
    write_json(out / "receipt.json", receipt)
    print(json.dumps({k: receipt[k] for k in (
        "task_id", "request_id", "shard_id", "status", "actual_count",
        "missing_frames", "invalid_frames", "media_decode", "render_wall_seconds")}, indent=2))
    if not success:
        print((out / "renderer.log").read_text(encoding="utf-8", errors="replace")[-16000:])
        raise SystemExit(1)

if __name__ == "__main__":
    main()

