"""Deterministic V8 telemetry and artifact-identity tests; no media generation."""
import copy
import os
import tempfile
import unittest
from pathlib import Path
from adaptive import initialize, synthetic_model

from telemetry import inventory, timing, make_receipt
from telemetry_verify import verify_stage
from renderer_profiles import validate, artifact_name

SCOPE = {"repository":"example/audit","run_id":321,"attempt":1,"head_sha":"fixture"}
DIGEST = "a" * 64


def fixture():
    plan = initialize(synthetic_model(), SCOPE, 2, 4, 5)
    rows, files = [], []
    for i, shard in enumerate(plan["pilot"]["include"],1):
        ident = {**shard,"kind":"synthetic_audit","profile":"audit","stage":"pilot",
                 "resolution":"none","scope":SCOPE,"plan_id":plan["plan_id"]}
        state = {"identity":ident,"started_ns":0,"observed_start_utc":"2026-12-09T00:00:00Z",
                 "phases":{k:{"seconds":v,"exit_code":0} for k,v in (("setup",.05),("render",1.65),("encode",.05))},
                 "upload_started_ns":2_000_000_000,
                 "frame_timing":timing([1_000_000_000+x*400_000_000 for x in range(4)],
                                      900_000_000,2_550_000_000,1_650_000_000)}
        receipt = make_receipt(state,"success",str(i),DIGEST,3_000_000_000)
        rows.append(receipt)
        files.append({"id":i,"name":receipt["artifact_name"],"digest":receipt["artifact_digest"],"expired":False})
    snapshot = {"repository":SCOPE["repository"],"run_id":321,"run_attempt":1,"head_sha":"fixture","artifacts":files}
    return plan, rows, snapshot


class TelemetryTests(unittest.TestCase):
    def test_fresh_exact_inventory(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            for i in range(1,5):
                p=root/f"{i:04d}.tick"
                p.write_text(str(i))
                os.utime(p,ns=(i*1_000_000_000,i*1_000_000_000))
            self.assertEqual(inventory(root,1,4,".tick"),[i*1_000_000_000 for i in range(1,5)])
            (root/"0005.tick").write_text("extra")
            with self.assertRaises(ValueError):
                inventory(root,1,4,".tick")
            (root/"0005.tick").unlink()
            (root/"0002.tick").write_text("")
            with self.assertRaises(ValueError):
                inventory(root,1,4,".tick")

    def test_timestamp_validation(self):
        stamps=[1_000_000_000,1_400_000_000,1_800_000_000]
        self.assertAlmostEqual(timing(stamps,900_000_000,2_000_000_000,1_100_000_000)["warm_seconds"],.8)
        for bad in ([0,1_400_000_000], [1_800_000_000,1_000_000_000], [1_000_000_000,1_000_000_000]):
            with self.assertRaises(ValueError):
                timing(bad,900_000_000,2_000_000_000,1_100_000_000)
        with self.assertRaises(ValueError):
            timing(stamps,900_000_000,2_000_000_000,100_000_000)

    def test_artifact_digest_and_scope(self):
        p, rows, state=fixture()
        self.assertEqual(verify_stage(p,p["pilot"],rows,state,"pilot")["status"],"PASS")
        for key,value in (("artifact_digest","sha256:"+"b"*64),("status","upload_failed"),
                          ("scope",dict(SCOPE,attempt=2)),("warm_intervals",999),
                          ("kind","historical_render"),("warm_seconds",float("nan")),
                          ("artifact_id",2),("upload_outcome","failure")):
            bad=copy.deepcopy(rows)
            bad[0][key]=value
            with self.assertRaises(ValueError):
                verify_stage(p,p["pilot"],bad,state,"pilot")
        with self.assertRaises(ValueError):
            verify_stage(p,p["pilot"],rows[:1],state,"pilot")
        with self.assertRaises(ValueError):
            verify_stage(p,p["pilot"],rows+rows[:1],state,"pilot")

    def test_invalid_receipts_preserve_failure_status(self):
        p,rows,_=fixture()
        ident={k:rows[0][k] for k in ("beat","first","last","name","profile","stage","scope","plan_id","kind","resolution")}
        state={"identity":ident,"phases":{},"started_ns":0,"observed_start_utc":"fixture"}
        self.assertEqual(make_receipt(state,"skipped","","",1)["status"],"workload_failed")
        state["phases"]={k:{"exit_code":0,"seconds":1} for k in ("setup","render","encode")}
        self.assertEqual(make_receipt(state,"failure","","",4_000_000_000)["status"],"upload_failed")
        self.assertEqual(make_receipt(state,"success","1","",4_000_000_000)["status"],"invalid_artifact_digest")
        self.assertEqual(make_receipt(state,"success","1",DIGEST,4_000_000_000)["status"],"invalid_telemetry")

    def test_guard_rejects_actual_render_on_control_branch(self):
        p,_,_=fixture()
        m=p["pilot"]
        self.assertEqual(len(validate("audit","pilot","none",m,branch="render-control-v8")[0]),2)
        with self.assertRaises(ValueError):
            validate("rc1","pilot","540x960",m,True,"render-control-v8")
        with self.assertRaises(ValueError):
            validate("rc1","pilot","540x960",m,False,"rc1-ep02-production")
        with self.assertRaises(ValueError):
            validate("unknown","pilot","none",m,False,"render-control-v8")
        self.assertEqual(artifact_name("rc1","held","B01-0001",2),"shot-B01-0001")


if __name__ == "__main__":
    unittest.main(verbosity=2)
