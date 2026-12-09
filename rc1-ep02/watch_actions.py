"""Read-only GitHub Actions watcher for a run already launched by the operator."""
import argparse
import json
import os
import re
import sys
import time
from urllib.error import URLError
from urllib.request import Request, urlopen


def watch(run_url, get, interval=300, limit=21600, now=time.monotonic, sleep=time.sleep, emit=print, allow_failed=False):
    deadline = now() + limit
    last = None
    audit_at = now() + 900
    progress = None
    while now() < deadline:
        run = get(run_url)
        state = (run["status"], run.get("conclusion"))
        if state != last:
            emit(f"{state[0]} {state[1] or ''} {run['html_url']}".strip())
            last = state
            audit_at = now() + 900
            if state[0] == "completed":
                return 0 if state[1] == "success" or allow_failed else 1
        elif now() >= audit_at:
            jobs = get(f"{run_url}/jobs?per_page=100")
            items = tuple(sorted((j["id"], j["status"], j.get("conclusion") or "") for j in jobs["jobs"]))
            terminal = sum(status == "completed" for _, status, _ in items)
            failed = [j["name"] for j in jobs["jobs"] if j.get("conclusion") in ("failure", "timed_out")]
            if items != progress:
                emit(f"Jobs completed {terminal}/{jobs['total_count']}, failed {len(failed)}")
                if failed:
                    emit("Failed jobs: " + ", ".join(failed))
                progress = items
            else:
                emit("No job status change for 15 min. Check the active step and its runtime budget.")
            audit_at = now() + 900
        delay = min(interval, deadline - now())
        if delay > 0:
            sleep(delay)
    emit("Local watch deadline reached. The GitHub run is still managed by Actions.")
    return 2


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=int)
    parser.add_argument("--repo", default="18032010thanh-stack/watermelon-zack-cloud")
    parser.add_argument("--interval", type=int, default=300)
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
