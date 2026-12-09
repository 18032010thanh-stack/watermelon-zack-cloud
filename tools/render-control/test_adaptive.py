"""Adaptive policy tests and real-log-format replay (no render)."""
import copy
import unittest
from pathlib import Path

from adaptive import initialize, adapt, synthetic_model, digest, receipt_ratios, check_initial
from adaptive_monitor import inspect_jobs
from pilot_receipt import from_completed_job
from scheduler import load_model, read_evidence
from matrix_plan import decode_matrix

SCOPE = {"repository": "example/audit", "run_id": 123, "attempt": 1, "head_sha": "test-sha"}


def synthetic_receipts(initial, ratios=(2, 2), setup=0.05):
    result = []
    for part, ratio in zip(initial["pilot"]["include"], ratios):
        intervals = part["last"] - part["first"]
        warm = 0.2 * intervals * ratio
        result.append(dict(part, scope=SCOPE, plan_id=initial["plan_id"],
                           kind="synthetic_audit", stage="pilot", status="success",
                           saved_frames=intervals + 1, warm_intervals=intervals,
                           setup_seconds=setup, warm_seconds=warm, work_seconds=setup + warm + 0.3))
    return result


class AdaptiveTests(unittest.TestCase):
    def setUp(self):
        self.model = synthetic_model()
        self.initial = initialize(self.model, SCOPE, 2, 4, 5)
        self.receipts = synthetic_receipts(self.initial)

    def test_adjust_only_held_work(self):
        r = adapt(self.model, self.initial, self.receipts)
        self.assertAlmostEqual(r["factors"]["B01"]["factor"], 2)
        self.assertEqual(len(r["alerts"]), 2)
        _, p = decode_matrix(self.initial["pilot"])
        _, h = decode_matrix(r["matrix"])
        self.assertFalse(p & h)
        self.assertEqual(p | h, set(self.model["weights"]))
        self.assertEqual(len(p), 8)
        self.assertEqual(len(h), 20)
        self.assertLessEqual(r["held_schedule"]["predicted_extra_runner_seconds"], 0.000001)
        self.assertLessEqual(r["held_schedule"]["best"]["predicted_parallel_seconds"],
                             r["held_schedule"]["original"]["predicted_parallel_seconds"])

    def test_disagreement_and_setup_outlier(self):
        r = adapt(self.model, self.initial, synthetic_receipts(self.initial, (1, 2.5), setup=200))
        self.assertEqual(r["factors"]["B01"]["factor"], 1)
        self.assertEqual(sum(x["type"] == "slow_setup" for x in r["alerts"]), 2)
        r = adapt(self.model, self.initial, synthetic_receipts(self.initial, (1, 1), setup=200))
        self.assertAlmostEqual(r["factors"]["B01"]["factor"], 1)
        self.assertEqual({x["type"] for x in r["alerts"]}, {"slow_setup"})

    def test_bounded_factor(self):
        for ratio, expected in ((4, 2.5), (0.1, 0.5)):
            r = adapt(self.model, self.initial, synthetic_receipts(self.initial, (ratio, ratio)))
            self.assertEqual(r["factors"]["B01"]["factor"], expected)

    def test_missing_failed_and_stale_receipts_stop_release(self):
        with self.assertRaises(ValueError):
            adapt(self.model, self.initial, self.receipts[:1])
        with self.assertRaises(ValueError):
            adapt(self.model, self.initial, self.receipts + self.receipts[:1])
        for key, value in (("scope", dict(SCOPE, attempt=2)), ("status","failure"),
                           ("saved_frames", 999), ("warm_seconds", float("nan")),
                           ("kind", "historical_render"), ("work_seconds", 0.01)):
            bad = copy.deepcopy(self.receipts)
            bad[0][key] = value
            with self.assertRaises(ValueError):
                adapt(self.model, self.initial, bad)

    def test_modified_plan_and_no_pilots(self):
        bad = copy.deepcopy(self.initial)
        bad["held"]["include"][0]["last"] += 1
        with self.assertRaises(ValueError):
            adapt(self.model, bad, self.receipts)
        with self.assertRaises(ValueError):
            initialize(self.model, SCOPE, 1)
        changed = {**self.model, "weights": dict(self.model["weights"])}
        changed["weights"][("B01",1)] += 1
        with self.assertRaises(ValueError):
            adapt(changed, self.initial, self.receipts)

    def test_recovery_boundaries(self):
        p = initialize(self.model, SCOPE, 2, preserve_boundaries=True)
        r = adapt(self.model, p, synthetic_receipts(p))
        self.assertEqual(sorted(decode_matrix(p["held"])[0]), sorted(decode_matrix(r["matrix"])[0]))

    def test_live_phase_alert_not_frame_percentage(self):
        issued = decode_matrix(self.initial["pilot"])[0]
        b, a, z = issued[0]
        job = {"name": f"render ({b}, {a}, {z}, {b}-{a:04d})",
               "id": 9, "run_id": 123, "run_attempt": 1, "head_sha": "test-sha",
               "status": "in_progress", "steps": [{"status": "in_progress",
                        "name": "Prepare pinned Blender and city", "started_at": "2026-12-09T00:00:00Z"}]}
        report = inspect_jobs(self.model, SCOPE, issued, [job], "2026-12-09T00:03:00Z")
        self.assertEqual(report[0]["state"], "late_phase")
        self.assertEqual(report[0]["phase"], "setup")
        job["steps"][0]["name"] = "Render full-motion shot range"
        report = inspect_jobs(self.model, SCOPE, issued, [job], "2026-12-09T00:03:00Z")
        self.assertEqual(report[0]["phase"], "render_encode")
        job["run_attempt"] = 2
        self.assertEqual(inspect_jobs(self.model, SCOPE, issued, [job], "2026-12-09T00:03:00Z")[0]["state"], "unverified_scope")

    def test_historical_trace_replay(self):
        # Retrospective replay: the timestamps are from R3; no claim of a new
        # independent benchmark or live run. Use a synthetic audit scope to
        # exercise the same-run receipt checks without inventing old API fields.
        path = Path(__file__).parent / "evidence/run-48236929989.json"
        evidence = read_evidence(path)
        model = load_model(evidence)
        model["kind"] = "historical_render"
        initial = initialize(model, SCOPE, 4, extra_seconds=300)
        receipts = []
        pilots = {f"render ({b}, {a}, {z}, {b}-{a:04d})" for b,a,z in decode_matrix(initial["pilot"])[0]}
        for j in evidence["jobs"]:
            if j["name"] in pilots:
                job = {**j, "run_id":123, "run_attempt":1, "head_sha":"test-sha"}
                receipts.append(from_completed_job(model, initial, job,
                          evidence["selected_log_events"][str(j["id"])], evidence["artifacts"]))
        r = adapt(model, initial, receipts)
        _, p = decode_matrix(initial["pilot"])
        _, h = decode_matrix(r["matrix"])
        self.assertEqual(len(p | h),772)
        self.assertFalse(p & h)
        for value in r["factors"].values():
            self.assertAlmostEqual(value["factor"],1,places=5)


if __name__ == "__main__":
    unittest.main(verbosity=2)
