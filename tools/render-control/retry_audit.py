#!/usr/bin/env python3
"""Audit a controlled selective rerun by actual execution times, not record IDs."""
import argparse
import json
from status import api, collect, snapshot


def execution_key(job):
    if not job.get("started_at") or not job.get("completed_at") or not job.get("runner_id"):
        raise ValueError("Execution timestamps or runner identity missing")
    return json.dumps([
        job["name"], job.get("head_sha"), job["runner_id"],
        job["started_at"], job["completed_at"], job["conclusion"],
        [[s.get(k) for k in ("number", "name", "status", "conclusion", "started_at", "completed_at")]
         for s in job.get("steps", [])]
    ], separators=(",", ":"))


def verify_retry(jobs, artifacts, keep_name, retry_name, artifact_name,
                 expected_id=None, expected_digest=None):
    kept = [j for j in jobs if j["name"] == keep_name]
    retried = [j for j in jobs if j["name"] == retry_name]
    assert kept and all(j["status"] == "completed" and j["conclusion"] == "success" for j in kept), kept
    assert len({execution_key(j) for j in kept}) == 1, "Preserved workload executed more than once"
    target_executions = {execution_key(j): j for j in retried}
    ordered = sorted(target_executions.values(), key=lambda j: j["started_at"])
    assert len(ordered) == 2 and [j["conclusion"] for j in ordered] == ["failure", "success"], ordered
    assert ordered[0]["completed_at"] <= ordered[1]["started_at"], ordered
    assert kept[0]["completed_at"] <= ordered[1]["started_at"], "Preserved job ran after retry started"
    available = [a for a in artifacts if a["name"] == artifact_name and not a.get("expired")]
    assert len(available) == 1, available
    artifact = available[0]
    assert kept[0]["started_at"] <= artifact["created_at"] <= kept[0]["completed_at"], artifact
    if expected_id is not None:
        assert artifact["id"] == expected_id, artifact
    if expected_digest is not None:
        assert artifact["digest"] == expected_digest, artifact
    return {
        "preserved_records": [j["id"] for j in kept],
        "preserved_distinct_executions": 1,
        "preserved_start": kept[0]["started_at"],
        "preserved_end": kept[0]["completed_at"],
        "retry_executions": [{"id": j["id"], "conclusion": j["conclusion"],
                              "started_at": j["started_at"]} for j in ordered],
        "artifact_id": artifact["id"],
        "digest": artifact.get("digest"),
        "result": "PASS"
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repo", required=True)
    p.add_argument("--run", required=True, type=int)
    p.add_argument("--keep-job", required=True)
    p.add_argument("--retry-job", required=True)
    p.add_argument("--artifact-name", required=True)
    p.add_argument("--expected-id", type=int)
    p.add_argument("--expected-digest")
    args = p.parse_args()
    jobs = collect(api, f"/repos/{args.repo}/actions/runs/{args.run}/jobs", "jobs", "?filter=all")
    state = snapshot(args.repo, args.run)
    result = verify_retry(jobs, state["artifacts"], args.keep_job, args.retry_job,
                          args.artifact_name, args.expected_id, args.expected_digest)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
