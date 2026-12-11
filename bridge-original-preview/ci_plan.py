#!/usr/bin/env python3
"""Plan exactly four still-image jobs, never an animation frame range."""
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
    if not (args.request.parent / "render.py").is_file():
        raise FileNotFoundError("Current original-bridge renderer is missing")
    matrix = {"include": [{"id": f"scene-{scene:02d}", "scene_id": scene} for scene in cfg["scene_ids"]]}
    values = {"matrix": json.dumps(matrix, separators=(",", ":")), "parallel": "4",
              "request_id": cfg["request_id"], "request_sha256": validated["raw_sha256"]}
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as out:
            for key, value in values.items():
                out.write(f"{key}={value}\n")
    print(json.dumps({"task_id": cfg["task_id"], "request_id": cfg["request_id"],
                      "stage": cfg["stage"], "allow_full": False, "expected_image_count": 4,
                      "matrix": matrix, "request_sha256": validated["raw_sha256"],
                      "render_settings_sha256": validated["render_settings_sha256"],
                      "source": source_manifest(args.request.parent, args.request)}, indent=2))


if __name__ == "__main__":
    main()
