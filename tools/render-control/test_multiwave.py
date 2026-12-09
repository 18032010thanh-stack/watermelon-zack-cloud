#!/usr/bin/env python3
"""Deterministic and historical replay checks for the multiwave planner."""
import copy
import json
import math
import tempfile
from pathlib import Path
import unittest

from matrix_plan import ROOT, decode_matrix, plan, verify_compatibility
from multiwave import schedule, search
from scheduler import coverage, load_model, read_evidence

EVIDENCE = ROOT / "tools/render-control/evidence"


class MultiwaveTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r3 = load_model(read_evidence(EVIDENCE / "run-48236929989.json"))
        cls.r4 = load_model(read_evidence(EVIDENCE / "run-48241882363.json"))

    def test_virtual_lanes_no_overlap(self):
        weights = {("B01", i): cost * 1000000 for i, cost in enumerate([1, 9, 3, 8, 2], 1)}
        parts = [("B01", i, i) for i in range(1, 6)]
        fifo = schedule(parts, weights, {"B01": 0}, 2)
        lpt = schedule(parts, weights, {"B01": 0}, 2, True)
        self.assertEqual(lpt["predicted_parallel_seconds"], 12)
        self.assertLess(lpt["predicted_parallel_seconds"], fifo["predicted_parallel_seconds"])
        for lane in (1, 2):
            rows = [r for r in lpt["shards"] if r["lane"] == lane]
            self.assertTrue(all(a["end_seconds"] <= b["start_seconds"] for a, b in zip(rows, rows[1:])))

    def test_more_jobs_than_slots(self):
        for cap in (1, 2, 4, 8, 12, 20):
            result = search(self.r3, cap, max_extra_runner_seconds=300)
            self.assertEqual(result["best"]["jobs"], 17)
            self.assertLessEqual(result["best"]["predicted_parallel_seconds"], result["original"]["predicted_parallel_seconds"])
            self.assertLessEqual(result["predicted_extra_runner_seconds"], 300.000001)
            parts, keys = decode_matrix(result["best"]["matrix"])
            coverage(parts, self.r3["weights"])
            self.assertEqual(len(keys), 772)

    def test_budget_and_recovery_boundaries(self):
        result = search(self.r3, 4, preserve_boundaries=True)
        parts, _ = decode_matrix(result["best"]["matrix"])
        self.assertEqual(sorted(parts), sorted(self.r3["baseline"]))
        self.assertAlmostEqual(result["predicted_extra_runner_seconds"], 0, places=5)
        with self.assertRaises(ValueError):
            search(self.r3, 4, min_jobs=16, preserve_boundaries=True)
        with self.assertRaises(ValueError):
            search(self.r3, 4, max_job_seconds=1)
        with self.assertRaises(ValueError):
            search(self.r3, 0)
        with self.assertRaises(ValueError):
            search(self.r3, 4, max_extra_runner_seconds=-1)

    def test_matrix_default_and_guards(self):
        matrix = {"include": [{"beat": b, "first": f, "last": l, "name": f"{b}-{f:04d}"} for b, f, l in self.r4["baseline"]]}
        request = {"mode": "patch", "resolution": "540x960"}
        out, cap, _ = plan(request, matrix, "patch", "540x960", False)
        self.assertEqual(out, matrix)
        self.assertEqual(cap, 20)
        request["scheduler"] = {"kind": "weighted_multiwave", "max_parallel": 2, "evidence_run": 48241882363}
        out, cap, result = plan(request, matrix, "patch", "540x960", False, verify=lambda m, r: self.assertEqual(m["resolution"], r))
        self.assertEqual(cap, 2)
        self.assertEqual(result["frames"], 204)
        self.assertEqual(decode_matrix(out)[1], decode_matrix(matrix)[1])
        for invalid in (0, 21, True):
            bad = copy.deepcopy(request)
            bad["scheduler"]["max_parallel"] = invalid
            with self.assertRaises(ValueError):
                plan(bad, matrix, "patch", "540x960", False)
        bad = copy.deepcopy(matrix)
        bad["include"].append(copy.deepcopy(bad["include"][0]))
        with self.assertRaises(ValueError):
            decode_matrix(bad)
        bad = {"include": [{"beat": "B99", "first": 1, "last": 2, "name": "B99-0001"}]}
        with self.assertRaisesRegex(ValueError, "lacks"):
            plan(request, bad, "patch", "540x960", False, verify=lambda *_: None)
        with self.assertRaisesRegex(ValueError, "resolution"):
            verify_compatibility(self.r4, "1080x1920")

    def test_revision_guard(self):
        self.assertEqual(verify_compatibility(self.r4, "540x960"), self.r4["source_sha"])
        with self.assertRaises(ValueError):
            verify_compatibility(self.r3, "540x960")


def write_replays():
    out = ROOT / "reports" / "v6"
    out.mkdir(parents=True, exist_ok=True)
    for source, counts in ((48236929989, [2, 4, 8, 12, 20]), (48241882363, [1, 2, 4, 20])):
        model = load_model(read_evidence(EVIDENCE / f"run-{source}.json"))
        for cap in counts:
            result = search(model, cap, max_extra_runner_seconds=300)
            (out / f"run-{source}-slots-{cap}.json").write_text(json.dumps(result, indent=2) + "\n")
            print("MULTIWAVE_RESULT=" + json.dumps({
                "run": source, "slots": cap, "jobs": result["best"]["jobs"],
                "original": result["original"]["predicted_parallel_seconds"],
                "best": result["best"]["predicted_parallel_seconds"],
                "saved": result["predicted_saved_seconds"],
                "extra_runner_seconds": result["predicted_extra_runner_seconds"],
                "selected": result["selected"]}, sort_keys=True))
    result = search(load_model(read_evidence(EVIDENCE / "run-48236929989.json")), 4,
                    min_jobs=10, max_jobs=20, max_extra_runner_seconds=0)
    (out / "r3-budgeted-search.json").write_text(json.dumps(result, indent=2) + "\n")
    print("BUDGETED_RESULT=" + json.dumps({
        "slots": 4, "jobs": result["best"]["jobs"], "original": result["original"]["predicted_parallel_seconds"],
        "best": result["best"]["predicted_parallel_seconds"], "saved": result["predicted_saved_seconds"],
        "extra_runner_seconds": result["predicted_extra_runner_seconds"], "selected": result["selected"]}))


if __name__ == "__main__":
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(MultiwaveTests)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    if not result.wasSuccessful():
        raise SystemExit(1)
    write_replays()
