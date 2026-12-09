#!/usr/bin/env python3
"""Read-only reconciliation of planned shards, terminal jobs and output metadata.

No retry, cancellation, media download or invented receipt. Missing telemetry is
not evidence of missing output. Same-attempt audit only; recovery across attempts
needs the V3 provenance audit, especially for legacy shot names.
"""
import argparse
import json
import re
from pathlib import Path
from adaptive import digest
from matrix_plan import decode_matrix
from renderer_profiles import artifact_name
from status import snapshot

FAILURES = {"failure","timed_out","cancelled","startup_failure","action_required"}
DIGEST = re.compile(r"sha256:[0-9a-f]{64}")


def available(a):
    return (not a.get("expired") and type(a.get("id")) is int and a["id"] > 0
            and type(a.get("bytes")) is int and a["bytes"] > 0
            and isinstance(a.get("digest"),str) and DIGEST.fullmatch(a["digest"]) is not None)


def reconcile(initial, adapted, state, held_policy="compact"):
    if held_policy not in ("full","compact"):
        raise ValueError("Unknown receipt policy")
    scope = initial["scope"]
    if (state["repository"],state["run_id"],state["run_attempt"],state["head_sha"]) != (
            scope["repository"],scope["run_id"],scope["attempt"],scope["head_sha"]):
        raise ValueError("Run scope mismatch")
    if scope["attempt"] != 1:
        raise ValueError("Cross-attempt recovery requires independent provenance evidence")
    body = dict(initial)
    if body.pop("plan_id") != digest(body):
        raise ValueError("Initial plan digest mismatch")
    if initial["kind"] not in ("synthetic_audit","historical_render"):
        raise ValueError("Invalid plan kind")
    profile = "audit" if initial["kind"] == "synthetic_audit" else "rc1"
    _, pk = decode_matrix(initial["pilot"])
    _, hk = decode_matrix(initial["held"])
    if pk & hk or initial["pilot_frames"] != len(pk) or initial["held_frames"] != len(hk):
        raise ValueError("Invalid original coverage")
    held = initial["held"]
    if adapted is not None:
        if adapted["scope"] != scope or adapted["plan_id"] != initial["plan_id"] or adapted["kind"] != initial["kind"]:
            raise ValueError("Adapted plan identity mismatch")
        held = adapted["matrix"]
        if decode_matrix(held)[1] != hk:
            raise ValueError("Adapted plan changed held coverage")
    rows = []
    expected_jobs = set()
    expected_files = set()
    for stage, matrix in (("pilot",initial["pilot"]),("held",held)):
        issued = stage == "pilot" or adapted is not None
        for shard in matrix["include"]:
            name = shard["name"]
            jname = f"{stage} / Shard ({name})"
            oname = artifact_name(profile,stage,name,scope["attempt"])
            tname = f"v8-telemetry-{stage}-{name}-a{scope['attempt']}"
            expected_jobs.add(jname)
            expected_files.update((oname,tname))
            jobs = [j for j in state["jobs"] if j["name"] == jname]
            outputs = [a for a in state["artifacts"] if a["name"] == oname]
            receipts = [a for a in state["artifacts"] if a["name"] == tname]
            job = jobs[0] if len(jobs) == 1 else None
            output = outputs[0] if len(outputs) == 1 else None
            output_valid = output is not None and available(output)
            policy = "full" if stage == "pilot" else held_policy
            receipt_state = ("ambiguous" if len(receipts) > 1 else
                "available_metadata_only" if len(receipts)==1 and available(receipts[0]) else
                "unavailable" if receipts else
                "omitted_by_policy" if policy == "compact" else "missing")
            if len(jobs)>1 or len(outputs)>1:
                decision = "REVIEW_AMBIGUOUS"
            elif not issued:
                decision = "REVIEW_UNEXPECTED_UNRELEASED_OUTPUT" if jobs or outputs else "NOT_RELEASED"
            elif not job:
                decision = "PRESERVE_OUTPUT_UNCONFIRMED_JOB" if output_valid else "JOB_NOT_OBSERVED"
            elif job["status"] != "completed":
                decision = "PRESERVE_OUTPUT_JOB_ACTIVE" if output_valid else "JOB_ACTIVE"
            elif job.get("conclusion") == "success":
                decision = "KEEP_OUTPUT_METADATA" if output_valid else "REVIEW_SUCCESS_MISSING_OUTPUT"
            elif output_valid:
                decision = "PRESERVE_OUTPUT_REVIEW_JOB"
            elif job.get("conclusion") in FAILURES:
                decision = "REVIEW_FAILED_NO_OUTPUT"
            elif job.get("conclusion") == "skipped":
                decision = "SKIPPED_NO_OUTPUT"
            else:
                decision = "REVIEW_UNKNOWN_CONCLUSION"
            rows.append({**shard,"stage":stage,"issued":issued,
                "units":shard["last"]-shard["first"]+1,
                "decision":decision,"job_id":job["id"] if job else None,
                "job_status":job["status"] if job else None,
                "job_conclusion":job.get("conclusion") if job else None,
                "failed_steps":job.get("failed_steps",[]) if job else [],
                "artifact":output if output_valid else None,
                "artifact_candidate_ids":[a["id"] for a in outputs],
                "receipt_state":receipt_state,
                "receipt_candidate_ids":[a["id"] for a in receipts]})
    unexpected_jobs = [j["id"] for j in state["jobs"] if re.match(r"^(pilot|held) / Shard \(",j["name"]) and j["name"] not in expected_jobs]
    unexpected_outputs = [a["id"] for a in state["artifacts"]
        if (a["name"].startswith(("v8-output-","v8-telemetry-")) or
            (profile=="rc1" and a["name"].startswith("shot-"))) and a["name"] not in expected_files]
    counts = {}
    for r in rows:
        counts[r["decision"]] = counts.get(r["decision"],0)+1
    known = sum(r["units"] for r in rows if r["decision"]=="KEEP_OUTPUT_METADATA")
    preserve = sum(r["units"] for r in rows if r["decision"].startswith("PRESERVE_OUTPUT"))
    return {"schema":1,"scope":scope,"plan_id":initial["plan_id"],
        "observed_at":state["observed_at"],"run_status":state["run_status"],
        "run_conclusion":state.get("run_conclusion"),
        "status":"COMPLETE_METADATA" if known==len(pk|hk) and not unexpected_jobs and not unexpected_outputs else "PARTIAL_OR_UNRESOLVED",
        "expected_units":len(pk|hk),"success_output_units":known,
        "preserved_review_units":preserve,"unresolved_units":len(pk|hk)-known-preserve,
        "decisions":counts,"shards":rows,
        "unexpected_job_ids":unexpected_jobs,"unexpected_artifact_ids":unexpected_outputs,
        "automatic_retries":0,
        "limitations":["Metadata presence is not ZIP, decode or visual approval.",
            "Receipt absence alone is never a retry reason. Read actual failure logs and V3 recovery policy.",
            "Compact receipt data remains in job logs if retained, not an uploaded receipt.",
            "In-run reporting may observe the reporting job as active; whole-run cancellation can prevent this reporter.",
            "No timing or progress inferred for missing receipts; first-attempt scope only."]}


def report_without_plan(state):
    return {"status":"PLAN_UNAVAILABLE","repository":state["repository"],"run_id":state["run_id"],
            "run_attempt":state["run_attempt"],"head_sha":state["head_sha"],
            "observed_at":state["observed_at"],"run_status":state["run_status"],
            "jobs":state["jobs"],"artifacts":state["artifacts"],"automatic_retries":0,
            "limitations":["No validated initial plan. Preserve available files; do not infer exact coverage or retry targets."]}


def markdown(result):
    lines=["# Render Control V9 reconciliation",f"Status: {result['status']}"]
    if "shards" not in result:
        return "\n".join(lines+["","Initial plan unavailable; inspect JSON inventory. No automatic retries."])+"\n"
    lines += [f"Expected units: {result['expected_units']}; successful output metadata: {result['success_output_units']}; preserved for review: {result['preserved_review_units']}; unresolved: {result['unresolved_units']}.",
              "", "| Shard | Job conclusion | Decision | Artifact ID | Receipt |",
              "| --- | --- | --- | --- | --- |"]
    for r in result["shards"]:
        aid=r["artifact"]["id"] if r["artifact"] else "-"
        lines.append(f"| {r['stage']}/{r['name']} | {r['job_conclusion'] or '-'} | {r['decision']} | {aid} | {r['receipt_state']} |")
    return "\n".join(lines+["","## Limits"]+["- "+s for s in result["limitations"]])+"\n"


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repo",required=True)
    p.add_argument("--run",required=True,type=int)
    p.add_argument("--initial",type=Path,required=True)
    p.add_argument("--adapted",type=Path)
    p.add_argument("--held-policy",choices=("full","compact"),default="compact")
    p.add_argument("--output",type=Path,required=True)
    args=p.parse_args()
    state=snapshot(args.repo,args.run)
    if args.initial.is_file():
        initial=json.loads(args.initial.read_text())
        adapted=json.loads(args.adapted.read_text()) if args.adapted and args.adapted.is_file() else None
        result=reconcile(initial,adapted,state,args.held_policy)
    else:
        result=report_without_plan(state)
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(result,indent=2)+"\n")
    args.output.with_suffix(".md").write_text(markdown(result))
    print("RECONCILIATION="+json.dumps({k:v for k,v in result.items() if k not in ("shards","jobs","artifacts","limitations")},sort_keys=True))


if __name__=="__main__":
    main()
