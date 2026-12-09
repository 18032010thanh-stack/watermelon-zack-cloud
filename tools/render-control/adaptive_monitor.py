"""Read-only late-step detector; no cancellation, retry or live-log assumptions."""
import datetime as dt
import math
from scheduler import seconds, job_cost


def utc(value):
    if not value:
        return None
    try:
        t = dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
        return t if t.tzinfo else None
    except (ValueError, TypeError, AttributeError):
        return None


def inspect_jobs(model, scope, issued, jobs, observed_at):
    """Use current GitHub job and step timestamps, not estimated frame progress.

    issued contains the actual matrix ranges which have been released. Caller must
    fetch jobs from the specified run's API. Older attempts/commits are ignored.
    """
    now = utc(observed_at)
    if now is None:
        raise ValueError("Timezone-aware observation timestamp required")
    names = {f"render ({b}, {a}, {z}, {b}-{a:04d})": (b, a, z) for b, a, z in issued}
    result = []
    for j in jobs:
        part = names.get(j.get("name"))
        if part is None:
            continue
        if (j.get("run_id") != scope["run_id"] or j.get("head_sha") != scope["head_sha"]
                or j.get("run_attempt") != scope["attempt"]):
            result.append({"job_id": j.get("id"), "name": j.get("name"), "state": "unverified_scope"})
            continue
        status = j.get("status")
        row = {"job_id": j.get("id"), "name": j["name"], "state": status}
        if status in ("queued", "waiting", "requested", "pending"):
            # Some GitHub responses lack a reliable job creation timestamp.
            start, phase, limit = utc(j.get("created_at")), "queue", 120
        elif status == "in_progress":
            active = [s for s in j.get("steps", []) if s.get("status") == "in_progress"]
            if len(active) != 1:
                row["state"] = "unknown_active_step"
                result.append(row)
                continue
            s = active[0]
            start = utc(s.get("started_at"))
            if s.get("name") == "Prepare pinned Blender and city":
                phase, limit = "setup", max(120, 3 * seconds(model["setup_us"]))
            elif s.get("name") == "Render full-motion shot range":
                predicted = max(0, seconds(job_cost(part, model["weights"], model["fixed"])
                                            - model["setup_us"]))
                phase, limit = "render_encode", max(2 * predicted, predicted + 60)
            else:
                row["state"] = "other_active_step"
                row["step"] = s.get("name")
                result.append(row)
                continue
        else:
            row["conclusion"] = j.get("conclusion")
            result.append(row)
            continue
        row.update({"phase": phase, "threshold_seconds": limit})
        if start is None or start > now:
            row["state"] = "unknown_phase_age"
        else:
            age = (now - start).total_seconds()
            row["age_seconds"] = age
            row["state"] = "late_phase" if age > limit else "within_threshold"
        result.append(row)
    return result
