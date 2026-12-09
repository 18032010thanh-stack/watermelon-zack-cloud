"""Terminal reconciliation checks using small deterministic metadata fixtures."""
import copy
import unittest
from adaptive import initialize, synthetic_model, digest
from reconcile import reconcile, report_without_plan
from renderer_profiles import artifact_name

SCOPE={"repository":"example/audit","run_id":321,"attempt":1,"head_sha":"fixture"}


def fixture():
    initial=initialize(synthetic_model(),SCOPE,2,4,5)
    adapted={"scope":SCOPE,"plan_id":initial["plan_id"],"kind":initial["kind"],"matrix":initial["held"]}
    state={"repository":SCOPE["repository"],"run_id":321,"run_attempt":1,"head_sha":"fixture",
           "observed_at":"2026-12-09T00:00:00Z","run_status":"completed","run_conclusion":"success",
           "jobs":[],"artifacts":[]}
    for stage,matrix in (("pilot",initial["pilot"]),("held",adapted["matrix"])):
        for shard in matrix["include"]:
            name=shard["name"]
            jid=len(state["jobs"])+1
            state["jobs"].append({"id":jid,"name":f"{stage} / Shard ({name})",
                                  "status":"completed","conclusion":"success","failed_steps":[]})
            state["artifacts"].append({"id":100+jid,"name":artifact_name("audit",stage,name,1),
                                       "bytes":200,"expired":False,"digest":"sha256:"+"a"*64})
            if stage=="pilot":
                state["artifacts"].append({"id":200+jid,"name":f"v8-telemetry-pilot-{name}-a1",
                                           "bytes":200,"expired":False,"digest":"sha256:"+"b"*64})
    return initial,adapted,state


class ReconcileTests(unittest.TestCase):
    def test_complete_even_without_optional_receipts(self):
        p,a,s=fixture()
        r=reconcile(p,a,s)
        self.assertEqual(r["status"],"COMPLETE_METADATA")
        self.assertEqual(r["success_output_units"],28)
        self.assertEqual(r["automatic_retries"],0)
        self.assertTrue(all(x["receipt_state"]=="omitted_by_policy" for x in r["shards"] if x["stage"]=="held"))

    def test_missing_required_receipt_does_not_destroy_output(self):
        p,a,s=fixture()
        s["artifacts"]=[x for x in s["artifacts"] if x["id"]!=201]
        r=reconcile(p,a,s)
        self.assertEqual(r["shards"][0]["receipt_state"],"missing")
        self.assertEqual(r["shards"][0]["decision"],"KEEP_OUTPUT_METADATA")

    def test_failed_or_cancelled_with_output_preserved(self):
        p,a,s=fixture()
        for c in ("failure","cancelled","timed_out"):
            s["jobs"][0]["conclusion"]=c
            r=reconcile(p,a,s)
            self.assertEqual(r["shards"][0]["decision"],"PRESERVE_OUTPUT_REVIEW_JOB")
            self.assertEqual(r["preserved_review_units"],4)
            self.assertEqual(r["unresolved_units"],0)
            self.assertEqual(r["status"],"PARTIAL_OR_UNRESOLVED")

    def test_failed_without_output_and_success_without_output(self):
        p,a,s=fixture()
        s["artifacts"]=[x for x in s["artifacts"] if x["id"]!=101]
        s["jobs"][0]["conclusion"]="failure"
        self.assertEqual(reconcile(p,a,s)["shards"][0]["decision"],"REVIEW_FAILED_NO_OUTPUT")
        s["jobs"][0]["conclusion"]="success"
        self.assertEqual(reconcile(p,a,s)["shards"][0]["decision"],"REVIEW_SUCCESS_MISSING_OUTPUT")

    def test_missing_job_and_unissued_stage(self):
        p,a,s=fixture()
        s["jobs"]=s["jobs"][1:]
        self.assertEqual(reconcile(p,a,s)["shards"][0]["decision"],"PRESERVE_OUTPUT_UNCONFIRMED_JOB")
        s["jobs"]=[j for j in s["jobs"] if j["name"].startswith("pilot /")]
        s["artifacts"]=[x for x in s["artifacts"] if "-held-" not in x["name"]]
        r=reconcile(p,None,s)
        self.assertEqual(r["decisions"]["NOT_RELEASED"],5)
        self.assertEqual(r["unresolved_units"],20)

    def test_duplicate_expired_or_bad_digest(self):
        p,a,s=fixture()
        s["artifacts"][0]["expired"]=True
        self.assertEqual(reconcile(p,a,s)["shards"][0]["decision"],"REVIEW_SUCCESS_MISSING_OUTPUT")
        s["artifacts"][0]["expired"]=False
        s["artifacts"][0]["digest"]="unverified"
        self.assertEqual(reconcile(p,a,s)["shards"][0]["decision"],"REVIEW_SUCCESS_MISSING_OUTPUT")
        s["artifacts"].append(dict(s["artifacts"][0],id=999))
        self.assertEqual(reconcile(p,a,s)["shards"][0]["decision"],"REVIEW_AMBIGUOUS")

    def test_scope_plan_and_missing_plan(self):
        p,a,s=fixture()
        for wrong in (dict(s,run_attempt=2),dict(s,head_sha="other")):
            with self.assertRaises(ValueError):
                reconcile(p,a,wrong)
        bad=copy.deepcopy(p)
        bad["held_frames"]+=1
        with self.assertRaises(ValueError):
            reconcile(bad,a,s)
        bad=copy.deepcopy(a)
        bad["matrix"]["include"].pop()
        with self.assertRaises(ValueError):
            reconcile(p,bad,s)
        self.assertEqual(report_without_plan(s)["status"],"PLAN_UNAVAILABLE")

if __name__=="__main__":
    unittest.main(verbosity=2)
