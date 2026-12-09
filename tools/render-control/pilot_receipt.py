#!/usr/bin/env python3
"""Build a strict pilot receipt from timestamped successful render job evidence.

Use the V4 log adapter. No media render or job retry is performed here.
"""
from profiler import parse_job
from adaptive import check_initial


def from_completed_job(model, initial, job, log, artifacts):
    pilots, _, _ = check_initial(model, initial)
    scope = initial["scope"]
    if model["kind"] != "historical_render":
        raise ValueError("Real render receipt requires a historical-render model")
    if (job.get("run_id") != scope["run_id"] or job.get("run_attempt") != scope["attempt"]
            or job.get("head_sha") != scope["head_sha"] or job.get("status") != "completed"
            or job.get("conclusion") != "success"):
        raise ValueError("Job must be a successful completed pilot in the same execution scope")
    expected = {f"render ({b}, {a}, {z}, {b}-{a:04d})": (b, a, z) for b, a, z in pilots}
    part = expected.get(job.get("name"))
    if part is None:
        raise ValueError("Job is not an issued pilot")
    row = parse_job(job, log, artifacts)
    if (not row["frame_sequence_matches"] or not row["artifact_api_match"]
            or row["artifact_expired"] or row["resolution"] != initial["resolution"]
            or row["setup_seconds"] is None or row["between_saves_seconds"] is None
            or row["observed_log_seconds"] is None):
        raise ValueError("Incomplete render telemetry or unavailable artifact")
    beat, first, last = part
    return {"scope": scope, "plan_id": initial["plan_id"], "kind": model["kind"],
            "stage": "pilot", "status": "success", "beat": beat, "first": first,
            "last": last, "name": f"{beat}-{first:04d}",
            "saved_frames": row["saved_frame_records"], "warm_intervals": row["warm_intervals"],
            "setup_seconds": row["setup_seconds"], "warm_seconds": row["between_saves_seconds"],
            "work_seconds": row["observed_log_seconds"], "job_id": job["id"],
            "artifact_id": row["artifact_id"]}
