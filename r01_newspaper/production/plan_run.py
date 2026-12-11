"""Validate the explicitly supplied R01 scope and emit a matrix; never dispatch."""
import argparse
import json
import os

from common import load_config

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--config")
args = parser.parse_args()
config, _ = load_config(args.config)
result = {"matrix": json.dumps({"include": config["jobs"]}, separators=(",", ":")),
          "assemble": str(bool(config.get("assemble", False))).lower(),
          "task_id": config["task_id"]}
if os.environ.get("GITHUB_OUTPUT"):
    with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as output:
        for key, value in result.items():
            output.write(f"{key}={value}\n")
print(json.dumps({"task_id": config["task_id"], "fps": config["fps"], "resolution": config["resolution"],
                  "jobs": [{"id": job["id"], "proof": job["proof"]} for job in config["jobs"]],
                  "assemble": config.get("assemble", False)}, indent=2))
