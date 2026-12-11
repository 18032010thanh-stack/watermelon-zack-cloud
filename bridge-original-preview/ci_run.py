#!/usr/bin/env python3
"""Render one bounded still and keep technical evidence separate from visual approval."""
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
from ci_contract import execution_identity, load_request, source_manifest


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--request", type=Path, required=True)
    parser.add_argument("--scene", type=int, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    validated = load_request(args.request)
    cfg = validated["config"]
    identity = execution_identity()
    expected_digest = os.environ.get("EXPECTED_REQUEST_SHA256")
    if not expected_digest or expected_digest != validated["raw_sha256"]:
        raise ValueError("Request differs from the validated planning step")
    if args.scene not in cfg["scene_ids"]:
        raise ValueError("This scene is outside the four approved stills")
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=True)
    if any(out.iterdir()):
        raise ValueError("Refuse nonempty output; never mix attempts or old imagery")
    filename = f"scene_{args.scene:02d}.png"
    receipt = {"schema_version": 1, "task_id": cfg["task_id"], "request_id": cfg["request_id"],
               "stage": cfg["stage"], "allow_full": False, "output_kind": "images",
               "shard_id": f"scene-{args.scene:02d}", "scene_id": args.scene,
               **identity, "request_sha256": validated["raw_sha256"],
               "render_settings_sha256": validated["render_settings_sha256"],
               "source": source_manifest(args.request.parent, args.request),
               "width": cfg["width"], "height": cfg["height"], "samples": cfg["samples"], "seed": cfg["seed"],
               "expected_image_count": 1, "started_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
               "status": "RUNNING", "media_decode": "NOT_RUN", "visual_approval": "NOT_ASSERTED",
               "full_render_authorization": "REQUIRES_USER_APPROVAL_AFTER_PREVIEW"}
    write_json(out / "receipt.json", receipt)
    started = time.monotonic()
    errors = []
    try:
        version = subprocess.run(["blender", "--version"], capture_output=True, text=True, check=True, timeout=30).stdout
        receipt["runtime_version_line"] = version.splitlines()[0]
        if receipt["runtime_version_line"] != "Blender 5.0.1":
            raise ValueError("Actual Blender version differs from the pinned runtime")
        renderer = (args.request.parent / "render.py").resolve()
        command = ["blender", "--background", "--python-exit-code", "1", "--python", str(renderer), "--",
                   "--scene", str(args.scene), "--output", str(out), "--samples", str(cfg["samples"]), "--seed", str(cfg["seed"])]
        process = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=600, check=False)
        (out / "renderer.log").write_bytes(process.stdout)
        sys.stdout.buffer.write(process.stdout)
        receipt["render_returncode"] = process.returncode
        if process.returncode != 0:
            raise ValueError("Renderer exited unsuccessfully")
        actual_names = sorted(p.name for p in out.glob("*.png"))
        receipt["actual_pngs"] = actual_names
        if actual_names != [filename]:
            raise ValueError(f"Expected exactly {filename}; got {actual_names}")
        raw = (out / filename).read_bytes()
        if raw[:8] != b"\x89PNG\r\n\x1a\n" or raw[12:16] != b"IHDR":
            raise ValueError("Renderer output is not a PNG with IHDR")
        width, height = struct.unpack(">II", raw[16:24])
        if (width, height) != (cfg["width"], cfg["height"]):
            raise ValueError(f"Wrong image dimensions: {width}x{height}")
        image_record = {"scene_id": args.scene, "file": filename, "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}
        receipt["images"] = [image_record]
        manifest = json.loads((out / "render_manifest.json").read_text())
        for key, expected in {"scene_id": args.scene, "width": cfg["width"], "height": cfg["height"],
                              "samples": cfg["samples"], "seed": cfg["seed"], "blender_version": "5.0.1", "engine": "CYCLES"}.items():
            if manifest.get(key) != expected:
                raise ValueError(f"Render manifest mismatch: {key}")
        for key in ("file", "bytes", "sha256"):
            if key in manifest and manifest[key] != image_record[key]:
                raise ValueError(f"Render manifest PNG record mismatch: {key}")
        receipt["renderer_manifest"] = manifest
        decode = subprocess.run(["ffmpeg", "-v", "error", "-xerror", "-i", str(out / filename),
                                 "-frames:v", "1", "-f", "null", "-"], capture_output=True, timeout=60)
        (out / "decode.log").write_bytes(decode.stdout + decode.stderr)
        receipt["media_decode"] = "PASS" if decode.returncode == 0 else "FAIL"
        if decode.returncode != 0:
            raise ValueError("PNG full decode failed")
    except subprocess.TimeoutExpired as exc:
        if exc.stdout:
            (out / "renderer_timeout.log").write_bytes(exc.stdout if isinstance(exc.stdout, bytes) else exc.stdout.encode())
        errors.append(f"Process timeout: {exc.cmd}")
    except (OSError, ValueError, struct.error, subprocess.CalledProcessError) as exc:
        errors.append(str(exc))
    receipt["render_wall_seconds"] = round(time.monotonic() - started, 3)
    receipt["actual_count"] = len(receipt.get("images", []))
    receipt["errors"] = errors
    receipt["status"] = "TECHNICAL_PASS" if not errors else "FAILED_OR_PARTIAL"
    receipt["finished_at"] = datetime.datetime.now(datetime.timezone.utc).isoformat()
    write_json(out / "receipt.json", receipt)
    print(json.dumps({k: receipt[k] for k in ("task_id", "request_id", "scene_id", "status", "actual_count",
                                             "media_decode", "render_wall_seconds", "errors", "full_render_authorization")}, indent=2))
    if errors:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
