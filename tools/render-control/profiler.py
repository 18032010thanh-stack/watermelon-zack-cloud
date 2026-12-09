#!/usr/bin/env python3
"""Read-only Actions profiler for the existing RC1 render log format.

Measures observed timestamps, never estimates ChatGPT tokens or billed minutes.
A render step includes startup and encode. Warm frame intervals are saved-image
intervals, not isolated GPU timing. No rendering, dispatch or retry.
"""
import argparse
import concurrent.futures
import datetime as dt
import json
import re
import statistics
import subprocess
from urllib.parse import parse_qs, urlsplit
from pathlib import Path
from status import api, collect

STAMP = re.compile(r"^\ufeff?(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d+)?Z)\s?(.*)$")
ANSI = re.compile(r"\x1b\[[0-?]*[ -/]*[@-~]")
SHARD = re.compile(r"^render \((B\d+), (\d+), (\d+), ([A-Za-z0-9_-]+)\)$")
FRAME = re.compile(r"""Saved:\s*['"][^'"]*/(\d+)\.png['"]""")
FINALIZED = re.compile(r"successfully finalized\. Artifact ID (\d+)")
ARCHIVE = "blender-5.0.1-linux-x64.tar.xz"


def timestamp(value):
    return dt.datetime.fromisoformat(value.replace("Z", "+00:00")) if value else None


def elapsed(start, end):
    if not start or not end:
        return None
    seconds = (timestamp(end) - timestamp(start)).total_seconds()
    return round(seconds, 6) if seconds >= 0 else None


def events(text):
    for line in text.splitlines():
        match = STAMP.match(ANSI.sub("", line))
        if match:
            yield match.groups()


def first(rows, predicate):
    return next((t for t, message in rows if predicate(message)), None)


def parse_job(job, text, artifacts=()):
    rows = list(events(text))
    if not rows:
        raise ValueError("No timestamped log lines")
    start, end = rows[0][0], rows[-1][0]
    setup = first(rows, lambda m: m.startswith("##[group]Run bash rc1-ep02/setup.sh"))
    render = first(rows, lambda m: m.startswith("##[group]Run mkdir -p shard"))
    upload = first(rows, lambda m: m.startswith("##[group]Run actions/upload-artifact@"))
    render_rows = [(t, m) for t, m in rows if render and timestamp(t) >= timestamp(render)
                   and (not upload or timestamp(t) < timestamp(upload))]
    setup_rows = [(t, m) for t, m in rows if setup and timestamp(t) >= timestamp(setup)
                  and (not render or timestamp(t) < timestamp(render))]
    frames = [(t, int(match.group(1))) for t, m in render_rows if (match := FRAME.search(m))]
    finalized = next(((t, int(match.group(1))) for t, m in rows
                      if upload and timestamp(t) >= timestamp(upload)
                      and (match := FINALIZED.search(m))), (None, None))
    ready, artifact_id = finalized
    remote = next((a for a in artifacts if a["id"] == artifact_id), None)
    shard = SHARD.fullmatch(job["name"])
    beat, first_frame, last_frame, shard_name = shard.groups() if shard else (None, None, None, None)
    expected = list(range(int(first_frame), int(last_frame) + 1)) if shard else None
    frame_ids = [frame for _, frame in frames]
    warm = elapsed(frames[0][0], frames[-1][0]) if len(frames) > 1 else None
    cache_miss = any("Cache not found for input keys:" in m for _, m in rows)
    cache_hit = any("Cache restored from key:" in m for _, m in rows)
    archive_missing = first(setup_rows, lambda m: ARCHIVE + ": FAILED open or read" in m)
    archive_verified = first(setup_rows, lambda m: m.strip() == ARCHIVE + ": OK")
    source = next((m.split("=", 1)[1].split(" elapsed=", 1)[0]
                   for _, m in setup_rows if m.startswith("BLENDER_SOURCE=")), None)
    resolution = next((m.strip().split(": ", 1)[1] for _, m in rows
                       if re.fullmatch(r"\s*RESOLUTION: \d+x\d+", m)), None)
    return {
        "job_id": job["id"], "name": job["name"], "conclusion": job.get("conclusion"),
        "run_attempt": job.get("run_attempt"), "url": job.get("html_url"),
        "api_created_at": job.get("created_at"), "api_started_at": job.get("started_at"),
        "api_completed_at": job.get("completed_at"),
        "log_start": start, "log_end": end,
        "observed_log_seconds": elapsed(start, end),
        "queue_seconds": elapsed(job.get("created_at"), job.get("started_at")),
        "beat": beat, "shard": shard_name, "resolution": resolution,
        "setup_started_at": setup, "render_started_at": render,
        "upload_started_at": upload, "artifact_finalized_at": ready,
        "before_setup_seconds": elapsed(start, setup),
        "setup_seconds": elapsed(setup, render),
        "render_encode_seconds": elapsed(render, upload),
        "first_save_at": frames[0][0] if frames else None,
        "last_save_at": frames[-1][0] if frames else None,
        "render_to_first_save_seconds": elapsed(render, frames[0][0]) if frames else None,
        "between_saves_seconds": warm,
        "warm_intervals": max(0, len(frames) - 1),
        "warm_seconds_per_frame": round(warm / (len(frames) - 1), 6) if warm is not None else None,
        "last_save_to_upload_seconds": elapsed(frames[-1][0], upload) if frames else None,
        "upload_finalize_seconds": elapsed(upload, ready),
        "after_finalize_seconds": elapsed(ready, end),
        "expected_frames": len(expected) if expected is not None else None,
        "saved_frame_records": len(frames),
        "frame_sequence_matches": frame_ids == expected if expected is not None else None,
        "cache_state": "mixed" if cache_hit and cache_miss else "hit" if cache_hit else "miss" if cache_miss else "unknown",
        "blender_source": source,
        "archive_missing_to_verified_seconds": elapsed(archive_missing, archive_verified),
        "artifact_id": artifact_id, "artifact_api_match": remote is not None if artifact_id else None,
        "artifact_bytes": remote.get("size_in_bytes") if remote else None,
        "artifact_api_created_at": remote.get("created_at") if remote else None,
        "artifact_expired": remote.get("expired") if remote else None
    }


def load_log(repo, job_id):
    # gh follows the Actions log redirect. Never include credentials or log bodies
    # in an error report, and never publish raw logs.
    result = subprocess.run(["gh", "api", "--method", "GET",
                             f"repos/{repo}/actions/jobs/{job_id}/logs"],
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            timeout=60, check=False)
    if result.returncode:
        raise RuntimeError(f"gh log retrieval failed (exit {result.returncode})")
    return result.stdout.decode("utf-8-sig", errors="replace")


def aggregate(rows, threshold):
    render = [r for r in rows if r["beat"]]
    measured = [r for r in render if r["setup_seconds"] is not None and r["render_encode_seconds"] is not None]
    slow = [r for r in measured if r["setup_seconds"] > threshold]
    fast = [r for r in measured if r["setup_seconds"] <= threshold]
    latest = max(render, key=lambda r: timestamp(r["log_end"])) if render else None
    latest_fast = max(fast, key=lambda r: timestamp(r["log_end"])) if fast else None
    beats = {}
    for beat in sorted({r["beat"] for r in render}):
        group = [r for r in render if r["beat"] == beat]
        warm = [r for r in group if r["frame_sequence_matches"] and r["between_saves_seconds"] is not None]
        intervals = sum(r["warm_intervals"] for r in warm)
        setups = [r["setup_seconds"] for r in group if r["setup_seconds"] is not None]
        beats[beat] = {
            "jobs": len(group), "saved_frames": sum(r["saved_frame_records"] for r in group),
            "warm_intervals": intervals,
            "pooled_warm_seconds_per_frame": round(sum(r["between_saves_seconds"] for r in warm) / intervals, 6) if intervals else None,
            "median_setup_seconds": statistics.median(setups) if setups else None
        }
    def total(group, key):
        values = [r[key] for r in group if r[key] is not None]
        return round(sum(values), 6) if values else None
    return {
        "observed_jobs": len(rows), "render_jobs": len(render),
        "render_jobs_with_phase_measurements": len(measured),
        "render_jobs_with_exact_frame_sequence": sum(r["frame_sequence_matches"] is True for r in render),
        "saved_frame_records": sum(r["saved_frame_records"] for r in render),
        "expected_frames_in_observed_render_jobs": sum(r["expected_frames"] for r in render),
        "observed_log_window_seconds": elapsed(min(rows, key=lambda r: timestamp(r["log_start"]))["log_start"],
                                                max(rows, key=lambda r: timestamp(r["log_end"]))["log_end"]) if rows else None,
        "sum_job_log_seconds": total(rows, "observed_log_seconds"),
        "sum_setup_seconds": total(render, "setup_seconds"),
        "sum_render_encode_seconds": total(render, "render_encode_seconds"),
        "sum_upload_finalize_seconds": total(render, "upload_finalize_seconds"),
        "slow_setup_threshold_seconds": threshold, "slow_setup_job_ids": [r["job_id"] for r in slow],
        "fast_setup_median_seconds": statistics.median([r["setup_seconds"] for r in fast]) if fast else None,
        "slow_setup_total_seconds": total(slow, "setup_seconds"),
        "last_finishing_render_job": latest["job_id"] if latest else None,
        "last_finishing_non_slow_render_job": latest_fast["job_id"] if latest_fast else None,
        "tail_after_last_non_slow_render_seconds": elapsed(latest_fast["log_end"], latest["log_end"]) if latest_fast and latest else None,
        "beats": beats
    }


def profile(repo, run_id, threshold, get=api, log=load_log):
    root = f"/repos/{repo}/actions/runs/{run_id}"
    run = get(root)
    if run["status"] != "completed":
        raise ValueError("Profile a completed run only; no polling")
    jobs = collect(get, root + "/jobs", "jobs", "?filter=latest")
    artifacts = collect(get, root + "/artifacts", "artifacts")
    eligible = [j for j in jobs if j["status"] == "completed" and j.get("conclusion") != "skipped"]
    rows, errors = [], []
    def one(j):
        try:
            return parse_job(j, log(repo, j["id"]), artifacts), None
        except Exception as e:
            # Do not include arbitrary exception strings/raw logs in a public report.
            return None, {"job_id": j["id"], "name": j["name"], "error_type": type(e).__name__}
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        for row, error in pool.map(one, eligible):
            if row:
                rows.append(row)
            else:
                errors.append(error)
    rows.sort(key=lambda r: r["name"])
    summary = aggregate(rows, threshold)
    coverage = not errors and len(rows) == len(eligible)
    phase_coverage = summary["render_jobs_with_phase_measurements"] == summary["render_jobs"]
    return {
        "repository": repo, "run_id": run_id, "run_url": run["html_url"],
        "run_attempt": run.get("run_attempt"), "run_conclusion": run.get("conclusion"),
        "head_sha": run.get("head_sha"), "run_created_at": run.get("created_at"),
        "observed_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "eligible_completed_jobs": len(eligible), "skipped_jobs": len(jobs) - len(eligible),
        "log_coverage_complete": coverage, "render_phase_coverage_complete": phase_coverage,
        "errors": errors, "summary": summary, "jobs": rows,
        "limitations": [
            "Latest logical job records only; not total compute across earlier retry attempts.",
            "Log spans are observed timestamp differences, not billed runner minutes or CPU time.",
            "Render step includes startup, rendering and encoding; saved-frame intervals are warm throughput.",
            "Last-finishing shard is an observed parallel-workload bottleneck, not a reconstructed DAG.",
            "Missing markers or logs remain unknown; artifact availability is not visual QA.",
            "ChatGPT pickup latency, token use and billing require separate evidence."
        ]
    }


def read_evidence(path):
    evidence = json.loads(path.read_text(encoding="utf-8"))
    selected = dict(evidence.get("selected_log_events", {}))
    for name in evidence.get("event_files", []):
        if not re.fullmatch(r"run-\d+-part\d+\.json", name):
            raise ValueError("Invalid event filename")
        part = json.loads((path.parent / name).read_text(encoding="utf-8"))
        if selected.keys() & part.keys():
            raise ValueError("Duplicate job evidence")
        selected.update(part)
    evidence["selected_log_events"] = selected
    return evidence


def profile_evidence(evidence, threshold):
    """Profile a trusted, read-only connector export of selected log events."""
    repo = evidence["repository"]
    run = evidence["run"]
    run_id = run["id"]
    root = f"/repos/{repo}/actions/runs/{run_id}"
    def get(path):
        if path == root:
            return run
        parsed = urlsplit(path)
        query = parse_qs(parsed.query)
        page = int(query.get("page", ["1"])[0])
        size = int(query.get("per_page", ["100"])[0])
        for key in ("jobs", "artifacts"):
            if parsed.path == root + "/" + key:
                return {key: evidence[key][(page - 1) * size:page * size]}
        raise ValueError("Unknown evidence path")
    def log(_repo, job_id):
        return evidence["selected_log_events"][str(job_id)]
    p = profile(repo, run_id, threshold, get, log)
    p["source"] = "connector_selected_log_events"
    p["limitations"].append("Connector export retains only phase markers, saved-frame events and log boundaries; no raw logs. API queue timestamps may be unavailable.")
    return p


def fmt(n):
    return "-" if n is None else f"{n:.2f}"


def markdown(p):
    s = p["summary"]
    lines = [f"# Render profiler — run {p['run_id']}", f"[GitHub run]({p['run_url']})",
             f"Observed UTC {p['observed_at']}; attempt {p['run_attempt']}; source: {p.get('source', 'unknown')}",
             f"Logs: {s['observed_jobs']}/{p['eligible_completed_jobs']}; render phase coverage: {s['render_jobs_with_phase_measurements']}/{s['render_jobs']}.",
             f"Exact frame sequences: {s['render_jobs_with_exact_frame_sequence']}/{s['render_jobs']}; saved frame records: {s['saved_frame_records']}.",
             "", "| Metric | Observed seconds |", "| --- | ---: |"]
    for key in ("observed_log_window_seconds", "sum_job_log_seconds", "sum_setup_seconds",
                "sum_render_encode_seconds", "sum_upload_finalize_seconds", "slow_setup_total_seconds",
                "tail_after_last_non_slow_render_seconds"):
        lines.append(f"| {key} | {fmt(s[key])} |")
    lines += ["", f"Slow setup threshold: {s['slow_setup_threshold_seconds']}s; jobs: {s['slow_setup_job_ids']}",
              f"Last finishing render job: {s['last_finishing_render_job']}; last non-slow: {s['last_finishing_non_slow_render_job']}.",
              "", "| Beat | Jobs | Saved frames | Warm seconds/frame (pooled) |", "| --- | ---: | ---: | ---: |"]
    for beat, b in s["beats"].items():
        lines.append(f"| {beat} | {b['jobs']} | {b['saved_frames']} | {fmt(b['pooled_warm_seconds_per_frame'])} |")
    lines += ["", "| Job | UTC log start | UTC log end | Setup s | Render+encode s | Upload s | Saved | Cache |",
              "| --- | --- | --- | ---: | ---: | ---: | ---: | --- |"]
    for r in p["jobs"]:
        link = f"https://github.com/{p['repository']}/actions/runs/{p['run_id']}/job/{r['job_id']}"
        name = r["name"].replace("|", r"\|").replace("\n", " ")
        lines.append(f"| [{name}]({link}) | {r['log_start']} | {r['log_end']} | {fmt(r['setup_seconds'])} | {fmt(r['render_encode_seconds'])} | {fmt(r['upload_finalize_seconds'])} | {r['saved_frame_records']} | {r['cache_state']} |")
    lines += ["", "## Limitations"] + ["- " + item for item in p["limitations"]]
    if p["errors"]:
        lines += ["", "Incomplete log coverage: " + json.dumps(p["errors"])]
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", default="18032010thanh-stack/watermelon-zack-cloud")
    parser.add_argument("--run", type=int, required=True)
    parser.add_argument("--evidence", type=Path, help="Trusted connector export for this run; avoids network log retrieval")
    parser.add_argument("--slow-setup", type=float, default=120)
    parser.add_argument("--out-dir", type=Path, required=True)
    a = parser.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", a.repo) or a.run < 1 or a.slow_setup <= 0:
        parser.error("Invalid repository, run ID or threshold")
    if a.evidence:
        evidence = read_evidence(a.evidence)
        if evidence["repository"] != a.repo or evidence["run"]["id"] != a.run:
            parser.error("Evidence repository/run mismatch")
        p = profile_evidence(evidence, a.slow_setup)
    else:
        p = profile(a.repo, a.run, a.slow_setup)
        p["source"] = "live_github_api"
    a.out_dir.mkdir(parents=True, exist_ok=True)
    (a.out_dir / f"run-{a.run}.json").write_text(json.dumps(p, indent=2) + "\n", encoding="utf-8")
    report = markdown(p)
    (a.out_dir / f"run-{a.run}.md").write_text(report, encoding="utf-8")
    print(report, end="")
    print("PROFILE_SUMMARY=" + json.dumps(p["summary"], separators=(",", ":")))
    if not p["log_coverage_complete"] or not p["render_phase_coverage_complete"]:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
