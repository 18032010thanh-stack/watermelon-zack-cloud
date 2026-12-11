#!/usr/bin/env python3
"""Feed actual connector API responses to the unmodified V10 snapshot function.

This is a transport adapter, not a replacement status/recovery implementation.
It refuses truncated first pages; callers must retrieve full pages when needed.
"""
from __future__ import annotations
import argparse
import importlib.util
import json
from pathlib import Path
import re


def unwrap(path):
    value = json.loads(Path(path).read_text(encoding="utf-8"))
    for _ in range(8):
        if isinstance(value, dict) and value.get("isError"):
            raise ValueError(f"Connector error cannot become a status snapshot: {path}")
        if isinstance(value, dict) and isinstance(value.get("structuredContent"), dict):
            value = value["structuredContent"]
        elif isinstance(value, dict) and isinstance(value.get("content"), str):
            value = json.loads(value["content"])
        else:
            break
    return value


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repo", required=True)
    p.add_argument("--run-id", required=True, type=int)
    p.add_argument("--run-json", type=Path, required=True)
    p.add_argument("--jobs-json", type=Path, required=True)
    p.add_argument("--artifacts-json", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+",a.repo) or a.run_id <= 0:
        raise ValueError("Invalid repository or run")
    run, jobs, artifacts = [unwrap(path) for path in (a.run_json,a.jobs_json,a.artifacts_json)]
    if "workflow_runs" in run:
        matches = [r for r in run["workflow_runs"] if r.get("id") == a.run_id]
        if len(matches) != 1:
            raise ValueError("Run collection does not contain exactly the requested run")
        run = matches[0]
    if run.get("id") != a.run_id or not run.get("head_sha") or not run.get("status"):
        raise ValueError("Missing or mismatched actual run identity")
    for data,key in ((jobs,"jobs"),(artifacts,"artifacts")):
        if not isinstance(data.get(key),list):
            raise ValueError(f"Missing {key} API array")
        if len(data[key]) >= 100 or data.get("total_count",len(data[key])) > len(data[key]):
            raise ValueError(f"Paginated {key} require complete explicit retrieval, not a truncated first page")
    for job in jobs["jobs"]:
        if job.get("run_id",a.run_id) != a.run_id:
            raise ValueError("Job belongs to another run")
    for artifact in artifacts["artifacts"]:
        if artifact.get("workflow_run",{}).get("id",a.run_id) != a.run_id:
            raise ValueError("Artifact belongs to another run")
    original = Path(__file__).parent/"vendor/render_control_v10/vendor/tools/render-control/status.py"
    spec = importlib.util.spec_from_file_location("original_v10_status",original)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    prefix = f"/repos/{a.repo}/actions/runs/{a.run_id}"
    def getter(path):
        if path == prefix:
            return run
        if path == prefix+"/jobs?filter=latest&per_page=100&page=1":
            return jobs
        if path == prefix+"/artifacts?per_page=100&page=1":
            return artifacts
        raise ValueError("Unexpected uncaptured API request: "+path)
    snapshot = module.snapshot(a.repo,a.run_id,get=getter)
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(snapshot,indent=2)+"\n",encoding="utf-8")
    a.output.with_suffix(".md").write_text(module.markdown(snapshot),encoding="utf-8")
    print(json.dumps({"snapshot":str(a.output),"run_id":a.run_id,"jobs":len(jobs["jobs"]),"artifacts":len(artifacts["artifacts"])}))


if __name__ == "__main__":
    main()
