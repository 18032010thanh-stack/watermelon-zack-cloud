"""Verify scope-bound telemetry against the run's actual artifact inventory."""
import argparse
import json
import math
from pathlib import Path
from adaptive import scope_from_env
from matrix_plan import decode_matrix
from renderer_profiles import artifact_name
from status import snapshot


def verify_stage(initial, matrix, receipts, state, stage):
    scope = initial["scope"]
    if (state["repository"] != scope["repository"] or state["run_id"] != scope["run_id"]
            or state["run_attempt"] != scope["attempt"] or state["head_sha"] != scope["head_sha"]):
        raise ValueError("GitHub run scope differs from the initial plan")
    _, expected_keys = decode_matrix(matrix)
    expected = {r["name"]: r for r in matrix["include"]}
    files = {a["id"]: a for a in state["artifacts"]}
    seen, ids, measured = set(), set(), set()
    for r in receipts:
        name = r.get("name")
        if name not in expected or name in seen:
            raise ValueError("Unexpected or duplicate telemetry shard")
        seen.add(name)
        shard = expected[name]
        if any(r.get(k) != v for k, v in shard.items()):
            raise ValueError("Telemetry range mismatch")
        if (r.get("scope") != scope or r.get("plan_id") != initial["plan_id"]
                or r.get("kind") != initial["kind"] or r.get("stage") != stage
                or r.get("resolution") != initial["resolution"] or r.get("status") != "success"
                or r.get("source") != "filesystem_mtime"):
            raise ValueError("Telemetry scope, type, stage or success mismatch")
        if r.get("phase_exit_codes") != {"setup": 0, "render": 0, "encode": 0} or r.get("upload_outcome") != "success":
            raise ValueError("Workload/upload did not succeed")
        profile = "audit" if initial["kind"] == "synthetic_audit" else "rc1"
        aid = r.get("artifact_id")
        a = files.get(aid)
        expected_name = artifact_name(profile, stage, name, scope["attempt"])
        if (r.get("profile") != profile or type(aid) is not int or aid in ids or not a
                or a["expired"] or a["name"] != expected_name or r.get("artifact_name") != expected_name
                or not a.get("digest") or a["digest"] != r.get("artifact_digest")):
            raise ValueError("Missing, reused or inconsistent output artifact identity")
        ids.add(aid)
        count = r["last"] - r["first"] + 1
        offsets = r.get("completion_offsets_ns", [])
        if (r.get("saved_frames") != count or r.get("warm_intervals") != count - 1
                or len(offsets) != count or offsets[0] != 0
                or any(type(v) is not int for v in offsets)
                or any(y <= x for x,y in zip(offsets,offsets[1:]))):
            raise ValueError("Invalid timing sequence")
        durations = [r.get(k) for k in ("setup_seconds","render_seconds","encode_seconds","upload_seconds","work_seconds","warm_seconds")]
        if any(type(x) not in (int,float) or not math.isfinite(x) or x < 0 for x in durations):
            raise ValueError("Invalid phase duration")
        setup, render, encode, upload, total, warm = durations
        if abs(warm - offsets[-1] / 1e9) > 1e-6 or warm > render + .01 or total + .01 < setup+render+encode+upload:
            raise ValueError("Contradictory timing receipt")
        measured.update((r["beat"],f) for f in range(r["first"],r["last"]+1))
    if seen != set(expected) or measured != expected_keys:
        raise ValueError("Incomplete stage telemetry; do not release held work")
    return {"stage":stage,"jobs":len(receipts),"units":len(measured),
            "artifact_ids":sorted(ids),
            "summed_setup_seconds":sum(r["setup_seconds"] for r in receipts),
            "summed_render_seconds":sum(r["render_seconds"] for r in receipts),
            "summed_encode_seconds":sum(r["encode_seconds"] for r in receipts),
            "summed_upload_seconds":sum(r["upload_seconds"] for r in receipts),
            "summed_observed_work_seconds":sum(r["work_seconds"] for r in receipts),
            "status":"PASS"}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--initial", type=Path, required=True)
    p.add_argument("--adapted", type=Path)
    p.add_argument("--stage", choices=("pilot","held"), required=True)
    p.add_argument("--receipts", type=Path, required=True)
    p.add_argument("--output", type=Path)
    a = p.parse_args()
    initial = json.loads(a.initial.read_text())
    if initial["scope"] != scope_from_env():
        raise ValueError("Initial plan is not from this execution")
    matrix = initial["pilot"]
    if a.stage == "held":
        if a.adapted is None:
            p.error("Held stage needs adapted plan")
        adapted = json.loads(a.adapted.read_text())
        if adapted["plan_id"] != initial["plan_id"] or adapted["scope"] != initial["scope"]:
            raise ValueError("Adapted plan scope mismatch")
        matrix = adapted["matrix"]
        if decode_matrix(matrix)[1] != decode_matrix(initial["held"])[1]:
            raise ValueError("Adapted plan changed held coverage")
    rows = [json.loads(p.read_text()) for p in sorted(a.receipts.glob("*.json"))]
    state = snapshot(initial["scope"]["repository"], initial["scope"]["run_id"])
    result = verify_stage(initial,matrix,rows,state,a.stage)
    if a.output:
        a.output.write_text(json.dumps(result,indent=2)+"\n")
    print("RC_VERIFIED_STAGE="+json.dumps(result,sort_keys=True))


if __name__ == "__main__":
    main()
