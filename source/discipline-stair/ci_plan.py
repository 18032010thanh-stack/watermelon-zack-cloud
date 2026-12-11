#!/usr/bin/env python3
"""Validate one task request and emit a bounded GitHub matrix."""
import argparse
import json
import os
from pathlib import Path
from ci_contract import load_request, source_manifest

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--request", type=Path, required=True)
    args = parser.parse_args()
    validated = load_request(args.request)
    cfg = validated["config"]
    renderer = args.request.parent / "render.py"
    if not renderer.is_file():
        raise FileNotFoundError("Current-task renderer is missing")
    matrix = {"include": [{"id": s["id"]} for s in validated["shards"]]}
    values = {
        "matrix": json.dumps(matrix, separators=(",", ":")),
        "parallel": str(cfg.get("max_parallel", 1)),
        "request_id": cfg["request_id"],
        "request_sha256": validated["raw_sha256"],
    }
    output_path = os.environ.get("GITHUB_OUTPUT")
    if output_path:
        with open(output_path, "a", encoding="utf-8") as out:
            for key, value in values.items():
                out.write(f"{key}={value}\n")
    print(json.dumps({
        "task_id": cfg["task_id"],
        "request_id": cfg["request_id"],
        "stage": cfg["stage"],
        "expected_frames": len(validated["frames"]),
        "shards": len(validated["shards"]),
        "request_sha256": validated["raw_sha256"],
        "render_settings_sha256": validated["render_settings_sha256"],
        "source": source_manifest(args.request.parent, args.request),
        "matrix": matrix,
    }, indent=2))

if __name__ == "__main__":
    main()

