#!/usr/bin/env python3
"""Notify on a verified artifact or an explicitly failed step; never dispatch work."""
import argparse
import datetime as dt
import hashlib
import os
import re
from status import api, collect, clean

REPO = "18032010thanh-stack/watermelon-zack-cloud"
ISSUE = 2


def timestamp():
    return dt.datetime.now(dt.timezone.utc).isoformat()


def notify(get, repo, run_id, attempt, shard, event, artifact_id=None, stage=None):
    """One writer per shard/event. Marker guards sequential retries, not concurrent races."""
    run = get(f"/repos/{repo}/actions/runs/{run_id}")
    if run.get("run_attempt") != attempt:
        raise ValueError("Run attempt changed; refuse stale notification")
    root = f"/repos/{repo}"
    path = f"{root}/issues/{ISSUE}/comments"
    marker = f"<!-- render-control-v2:{run_id}:{attempt}:{shard}:{event} -->"
    if any(marker in (c.get("body") or "") for c in collect(get, path, None)):
        return {"state": "duplicate", "marker": marker}
    now = timestamp()
    lines = [marker, f"## Render Control V2 — {event.upper()}",
             f"Run: [{run_id}]({run['html_url']}) · attempt {attempt}",
             f"Shard: \`{shard}\` · observed UTC: {now}"]
    if event == "artifact":
        if not artifact_id:
            raise ValueError("Artifact ID required")
        a = get(f"{root}/actions/artifacts/{artifact_id}")
        if a.get("expired") or a["id"] != artifact_id:
            raise ValueError("Artifact missing or expired")
        files = collect(get, f"{root}/actions/runs/{run_id}/artifacts", "artifacts")
        if not any(x["id"] == artifact_id and not x.get("expired") for x in files):
            raise ValueError("Artifact does not belong to the selected run")
        lines += [
            f"Artifact available: [{clean(a['name'])}](https://github.com/{repo}/actions/runs/{run_id}/artifacts/{artifact_id})",
            f"ID {artifact_id} · {a.get('size_in_bytes')} bytes · created {a.get('created_at')}",
            "Upload confirmed by API. Not a claim of job completion, decoded output or visual approval."
        ]
    elif event == "failure":
        if not stage:
            raise ValueError("Failed step required")
        lines += [f"Failed step: {clean(stage)}",
                  "A workload step reported failure. The runner may still be performing finalization.",
                  "Inspect the run's actual logs before deciding whether to retry. No automatic retry."]
    else:
        raise ValueError("Unknown event")
    lines += ["", "Infrastructure notification only; no private logs or secrets."]
    result = get(path, {"body": "\n".join(lines)})
    return {"state": "posted", "marker": marker, "url": result["html_url"], "observed_at": now}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--shard", required=True)
    p.add_argument("--event", required=True, choices=["artifact", "failure"])
    p.add_argument("--artifact-id", type=int)
    p.add_argument("--stage")
    a = p.parse_args()
    if os.environ.get("GITHUB_REPOSITORY") != REPO:
        p.error("Use only in the explicitly configured trusted repository")
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,80}", a.shard):
        p.error("Invalid shard identifier")
    run_id = int(os.environ["GITHUB_RUN_ID"])
    attempt = int(os.environ["GITHUB_RUN_ATTEMPT"])
    result = notify(api, REPO, run_id, attempt, a.shard, a.event, a.artifact_id, a.stage)
    print("RENDER_CONTROL_EVENT=" + result["state"])
    if result.get("url"):
        print("NOTIFICATION_COMMENT=" + result["url"])


if __name__ == "__main__":
    main()
