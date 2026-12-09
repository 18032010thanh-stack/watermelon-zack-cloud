"""Read-only GitHub Actions watcher for an existing run; no job writes."""
import argparse
import json
import os
import re
import sys
import time
from urllib.error import URLError
from urllib.request import Request, urlopen


def list_all(get, url, key):
    items = []
    page = 1
    while True:
        result = get(f"{url}?per_page=100&page={page}")
        batch = result[key]
        items.extend(batch)
        total = result.get("total_count", len(items))
        if len(items) >= total:
            return items
        if not batch:
            raise ValueError(f"Incomplete {key} listing")
        page += 1


def watch(run_url, get, interval=60, limit=21600, now=time.monotonic, sleep=time.sleep, emit=print, allow_failed=False):
    deadline = now() + limit
    last_state = None
    last_jobs = None
    seen_artifacts = set()
    while now() < deadline:
        run = get(run_url)
        state = (run["status"], run.get("conclusion"))
        if state != last_state:
            emit(f"{state[0]} {state[1] or ''} {run['html_url']}".strip())
            last_state = state
        # Audit each poll, including the first and terminal observations.
        jobs = list_all(get, f"{run_url}/jobs", "jobs")
        items = tuple(sorted((j["id"], j["status"], j.get("conclusion") or "") for j in jobs))
        if items != last_jobs:
            terminal = sum(status == "completed" for _, status, _ in items)
            failed = [j for j in jobs if j.get("conclusion") in ("failure", "timed_out", "cancelled", "startup_failure")]
            emit(f"Jobs completed {terminal}/{len(jobs)}, failed {len(failed)}")
            for job in failed:
                emit(f"JOB_ATTENTION id={job['id']} conclusion={job['conclusion']} name={job['name']}")
            last_jobs = items
        artifacts = list_all(get, f"{run_url}/artifacts", "artifacts")
        for artifact in sorted(artifacts, key=lambda a: (a.get("created_at", ""), a["id"])):
            aid = artifact["id"]
            if aid not in seen_artifacts and not artifact.get("expired", False):
                emit(f"ARTIFACT_READY id={aid} name={artifact['name']} created_at={artifact.get('created_at', '')}")
                seen_artifacts.add(aid)
        if state[0] == "completed":
            return 0 if state[1] == "success" or allow_failed else 1
        delay = min(interval, deadline - now())
        if delay > 0:
            sleep(delay)
    emit("Local watch deadline reached. The GitHub run is still managed by Actions.")
    return 2


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=int)
    parser.add_argument("--repo", default="18032010thanh-stack/watermelon-zack-cloud")
    parser.add_argument("--interval", type=int, default=60)
    parser.add_argument("--timeout-minutes", type=int, default=360)
    parser.add_argument("--allow-failed", action="store_true", help="Exit successfully when the source run is terminal")
    args = parser.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", args.repo):
        parser.error("Use owner/repo")
    if args.run < 1 or args.interval < 60 or args.timeout_minutes < 1:
        parser.error("Use a positive run and timeout, and an interval of at least 60 s")
    base = f"https://api.github.com/repos/{args.repo}/actions/runs/{args.run}"
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "rc1-actions-watcher"}
    token = os.environ.get("GH_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"

    def get(url):
        with urlopen(Request(url, headers=headers), timeout=20) as response:
            return json.load(response)

    try:
        return watch(base, get, args.interval, args.timeout_minutes * 60, emit=lambda line: print(line, flush=True), allow_failed=args.allow_failed)
    except (URLError, TimeoutError, ValueError, KeyError) as error:
        print(f"Cannot read Actions status ({type(error).__name__}). Check the run in GitHub.", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
