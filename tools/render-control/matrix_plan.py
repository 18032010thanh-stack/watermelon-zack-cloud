#!/usr/bin/env python3
"""Opt-in RC1 production matrix adapter. Does not launch render jobs itself."""
import argparse
import json
import re
import subprocess
from pathlib import Path

from scheduler import coverage, load_model, read_evidence
from multiwave import search

ROOT = Path(__file__).resolve().parents[2]
WORKFLOW = ".github/workflows/rc1-ep02-production.yml"
KNOWN_SETUP_TRANSITION = (
    "aa074c24e546b8eb75cebe9a1f06a2a32e9ce8d0",
    "04515da6ef97bf946157c54aa05ee8c114f4c4d3",
)
CONTROL_ONLY = {
    "rc1-ep02/render-request.json",
    "rc1-ep02/CHAT_HANDOFF.md",
    "rc1-ep02/watch_actions.py",
    "rc1-ep02/test_watch_actions.py",
}
CONFIG_KEYS = {"kind", "max_parallel", "evidence_run", "min_jobs", "max_jobs",
               "max_extra_runner_seconds", "max_job_seconds"}


def git(*args, timeout=60):
    return subprocess.check_output(
        ["git", "-C", str(ROOT), *args], text=True, timeout=timeout
    ).strip()


def render_contract(text):
    # Compare the actual render environment, renderer, dependencies, and upload
    # contract, not the planner or the matrix parallelism.
    body = text.split("\n  render:\n", 1)[1].split("\n  bundle_patch:\n", 1)[0]
    return body.split("\n    env:\n", 1)[1]


def verify_compatibility(model, resolution):
    if model["resolution"] != resolution:
        raise ValueError("Evidence resolution differs from requested resolution")
    source = model["source_sha"]
    if not isinstance(source, str) or not re.fullmatch(r"[0-9a-f]{40}", source):
        raise ValueError("Evidence must identify an immutable source commit")
    try:
        git("cat-file", "-e", source + "^{commit}")
    except subprocess.CalledProcessError:
        # Fetch only the immutable evidence commit, not the complete history.
        git("fetch", "--no-tags", "--depth=1", "origin", source)
    changed = set(git("diff", "--name-only", source, "HEAD", "--", "rc1-ep02").splitlines())
    changed -= CONTROL_ONLY
    if "rc1-ep02/setup.sh" in changed:
        before = git("rev-parse", source + ":rc1-ep02/setup.sh")
        after = git("rev-parse", "HEAD:rc1-ep02/setup.sh")
        if (before, after) == KNOWN_SETUP_TRANSITION:
            # This exact transition changes bounded download/fallback behavior;
            # the Blender release and checksummed city input are unchanged.
            changed.remove("rc1-ep02/setup.sh")
    if changed:
        raise ValueError("Render inputs differ from evidence: " + ", ".join(sorted(changed)))
    if render_contract(git("show", source + ":" + WORKFLOW)) != render_contract(
        git("show", "HEAD:" + WORKFLOW)
    ):
        raise ValueError("Render execution contract differs from evidence")
    if git("diff", "--name-only", "HEAD", "--", "rc1-ep02", WORKFLOW):
        raise ValueError("Uncommitted render input changes are not supported")
    return source


def decode_matrix(matrix):
    if not isinstance(matrix, dict) or set(matrix) != {"include"}:
        raise ValueError("Expected a shards.py include matrix")
    include = matrix["include"]
    if not isinstance(include, list) or not 1 <= len(include) <= 256:
        raise ValueError("Matrix must contain 1..256 jobs")
    parts = []
    keys = set()
    for row in include:
        if not isinstance(row, dict) or set(row) != {"beat", "first", "last", "name"}:
            raise ValueError("Unexpected matrix fields")
        beat, first, last = row["beat"], row["first"], row["last"]
        if (not isinstance(beat, str) or not re.fullmatch(r"B[0-9]{2}", beat)
                or type(first) is not int or type(last) is not int
                or not 1 <= first <= last <= 9999
                or row["name"] != f"{beat}-{first:04d}"):
            raise ValueError("Invalid shard identity or frame range")
        parts.append((beat, first, last))
        for frame in range(first, last + 1):
            key = (beat, frame)
            if key in keys:
                raise ValueError("Overlapping requested frame ranges")
            keys.add(key)
    return parts, keys


def plan(request, matrix, mode, resolution, reuse, verify=verify_compatibility):
    parts, keys = decode_matrix(matrix)
    if request.get("mode") != mode or request.get("reuse", False) is not reuse:
        raise ValueError("Request does not match validated production mode")
    config = request.get("scheduler", {})
    if not isinstance(config, dict) or set(config) - CONFIG_KEYS:
        raise ValueError("Unknown scheduler configuration")
    cap = config.get("max_parallel", 20)
    if type(cap) is not int or not 1 <= cap <= 20:
        raise ValueError("max_parallel must be within existing 1..20 runner cap")
    kind = config.get("kind", "legacy")
    if kind == "legacy":
        if set(config) - {"kind", "max_parallel"}:
            raise ValueError("Weighted options require explicit weighted_multiwave")
        return matrix, cap, {"kind": "legacy", "jobs": len(parts),
                             "frames": len(keys), "max_parallel": cap}
    if kind != "weighted_multiwave":
        raise ValueError("Unknown scheduler kind")
    run = config.get("evidence_run")
    if type(run) is not int or run <= 0:
        raise ValueError("A verified evidence_run ID is required")
    model = load_model(read_evidence(ROOT / "tools/render-control/evidence" / f"run-{run}.json"))
    if model["source_run"] != run:
        raise ValueError("Evidence run identity mismatch")
    verify(model, resolution)
    missing = keys - model["weights"].keys()
    if missing:
        raise ValueError(f"Evidence lacks {len(missing)} requested frame timings; use legacy")
    model = {**model, "weights": {k: model["weights"][k] for k in keys},
             "baseline": parts}
    # Reuse mode must keep artifact identities. Smoke mode must keep risk cues.
    preserve = reuse or mode == "smoke"
    max_seconds = config.get("max_job_seconds", 9000)
    if type(max_seconds) not in (int, float) or not 0 < max_seconds <= 9000:
        raise ValueError("Predicted job budget must be <= 9000 seconds")
    result = search(
        model, cap, min_jobs=config.get("min_jobs"), max_jobs=config.get("max_jobs"),
        max_extra_runner_seconds=config.get("max_extra_runner_seconds", 0),
        max_job_seconds=max_seconds, preserve_boundaries=preserve
    )
    selected = result["best"]["matrix"]
    new_parts, new_keys = decode_matrix(selected)
    if keys != new_keys or (preserve and sorted(new_parts) != sorted(parts)):
        raise AssertionError("Planner changed requested coverage or recovery identities")
    coverage(new_parts, model["weights"])
    return selected, cap, result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--request", type=Path, required=True)
    p.add_argument("--matrix", type=Path, required=True)
    p.add_argument("--mode", choices=("smoke", "preview", "final", "patch"), required=True)
    p.add_argument("--resolution", choices=("540x960", "1080x1920"), required=True)
    p.add_argument("--reuse", choices=("true", "false"), required=True)
    p.add_argument("--github-output", type=Path, required=True)
    p.add_argument("--report", type=Path)
    a = p.parse_args()
    matrix, cap, report = plan(json.loads(a.request.read_text()),
                               json.loads(a.matrix.read_text()), a.mode,
                               a.resolution, a.reuse == "true")
    if a.report:
        a.report.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    with a.github_output.open("a", encoding="utf-8") as f:
        f.write("matrix=" + json.dumps(matrix, separators=(",", ":")) + "\n")
        f.write("max_parallel=" + str(cap) + "\n")
    print(json.dumps({"kind": report["kind"], "jobs": len(matrix["include"]),
                      "max_parallel": cap, "frames": report["frames"]}, sort_keys=True))


if __name__ == "__main__":
    main()
