#!/usr/bin/env python3
"""Measure harmless synthetic work inside the actual GitHub runner."""
import argparse
import json
import os
import time
from pathlib import Path
from adaptive import scope_from_env, synthetic_model


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--stage", choices=("pilot", "held"), required=True)
    p.add_argument("--plan-id", required=True)
    a = p.parse_args()
    if os.environ.get("GITHUB_REF_NAME") != "render-control-v7":
        p.error("Demo restricted to the infrastructure audit branch")
    shard = json.loads(os.environ["SHARD_JSON"])
    b, first, last = shard["beat"], shard["first"], shard["last"]
    if b not in ("B01", "B02") or not 1 <= first <= last <= (16 if b == "B01" else 12):
        raise ValueError("Invalid synthetic shard")
    begin = time.perf_counter()
    time.sleep(0.05)
    setup = time.perf_counter() - begin
    saves = []
    # Deliberate controlled slowdown: B01 costs twice the baseline.
    # These are synthetic workload intervals, NOT rendered frames.
    for frame in range(first, last + 1):
        time.sleep(0.4 if b == "B01" else 0.2)
        saves.append((frame, time.perf_counter()))
    elapsed = time.perf_counter() - begin
    receipt = dict(shard, scope=scope_from_env(), plan_id=a.plan_id,
                   stage=a.stage, kind="synthetic_audit", status="success",
                   saved_frames=len(saves), warm_intervals=len(saves)-1,
                   warm_seconds=saves[-1][1]-saves[0][1],
                   setup_seconds=setup, work_seconds=elapsed)
    Path("receipts").mkdir(exist_ok=True)
    Path("receipts", shard["name"] + ".json").write_text(json.dumps(receipt, indent=2))
    print("V7_RECEIPT=" + json.dumps(receipt, separators=(",", ":")))


if __name__ == "__main__":
    main()
