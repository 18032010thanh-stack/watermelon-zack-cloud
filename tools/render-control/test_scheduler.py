"""Scheduler checks: exhaustive small partitions and historical replay invariants."""
import copy
import itertools
import unittest
from pathlib import Path
from scheduler import (regions, optimize, job_cost, coverage, load_model,
                       simulate, read_evidence)

HERE = Path(__file__).parent


class SchedulerTests(unittest.TestCase):
    def test_exact_optimum_against_exhaustive_partitions(self):
        # Uneven weights, beat boundaries and a gap in B01.
        weights = {("B01", 1): 9, ("B01", 2): 1, ("B01", 3): 8,
                   ("B01", 8): 4, ("B01", 9): 7,
                   ("B02", 1): 3, ("B02", 2): 11, ("B02", 3): 2}
        fixed = {"B01": 4, "B02": 7}
        keys = sorted(weights)
        mandatory = {i for i in range(1, len(keys))
                     if keys[i][0] != keys[i-1][0] or keys[i][1] != keys[i-1][1] + 1}
        optional = sorted(set(range(1, len(keys))) - mandatory)
        for count in range(len(regions(weights)), len(weights) + 1):
            best = None
            for extra in itertools.combinations(optional, count - len(mandatory) - 1):
                cuts = [0] + sorted(mandatory | set(extra)) + [len(keys)]
                parts = [(keys[a][0], keys[a][1], keys[b-1][1])
                         for a, b in zip(cuts, cuts[1:])]
                coverage(parts, weights)
                cost = max(job_cost(g, weights, fixed) for g in parts)
                best = cost if best is None else min(best, cost)
            candidate = optimize(weights, fixed, count)
            self.assertEqual(len(candidate), count)
            self.assertEqual(max(job_cost(g, weights, fixed) for g in candidate), best)

    def test_coverage_rejects_gaps_overlap_and_omissions(self):
        weights = {("B01", 1): 1, ("B01", 2): 1, ("B01", 5): 1}
        for wrong in [[("B01",1,5)], [("B01",1,2),("B01",2,2),("B01",5,5)],
                      [("B01",1,2)]]:
            with self.assertRaises(ValueError):
                coverage(wrong, weights)
        with self.assertRaises(ValueError):
            optimize(weights, {"B01":1}, 1)

    def test_r3_replay_and_equal_count(self):
        model = load_model(read_evidence(HERE / "evidence/run-48236929989.json"))
        result = simulate(model, 20, 3)
        self.assertEqual(result["source_frames"], 772)
        self.assertEqual(result["resolution"], "540x960")
        self.assertEqual(result["warm_frame_measurements"], 755)
        self.assertEqual(result["first_frame_estimates"], 17)
        self.assertEqual(len(result["requested_regions"]), 3)
        original, same, extra = (result["scenarios"][k] for k in
                                 ("original_normalized","weighted_same_count","weighted_extra_slots"))
        self.assertEqual([x["jobs"] for x in (original, same, extra)], [17,17,20])
        self.assertTrue(all(x["frames"] == 772 for x in (original,same,extra)))
        self.assertLessEqual(same["predicted_parallel_seconds"], original["predicted_parallel_seconds"])
        self.assertLessEqual(extra["predicted_parallel_seconds"], same["predicted_parallel_seconds"])
        self.assertEqual(simulate(model,20,3), result)
        # Independent setup assumption applied to BOTH schedules, not a claimed measured speedup.
        s = simulate(load_model(read_evidence(HERE / "evidence/run-48236929989.json"),
                                setup_override=96),20,3)
        self.assertEqual(s["normalized_setup_seconds"],96)
        self.assertAlmostEqual(s["scenarios"]["weighted_same_count"]["predicted_saved_seconds"],
                               same["predicted_saved_seconds"],places=4)
        with self.assertRaises(ValueError):
            simulate(model,16)
        with self.assertRaises(ValueError):
            simulate(model,20,4)

    def test_r4_preserves_disjoint_ranges(self):
        model = load_model(read_evidence(HERE / "evidence/run-48241882363.json"))
        result = simulate(model,20)
        self.assertEqual(result["source_frames"],204)
        self.assertEqual(result["resolution"],"540x960")
        self.assertEqual(result["first_frame_estimates"],5)
        self.assertEqual(len(result["requested_regions"]),5)
        old = result["scenarios"]["original_normalized"]
        same = result["scenarios"]["weighted_same_count"]
        self.assertEqual(old["shards"],same["shards"])
        self.assertEqual(same["predicted_saved_seconds"],0)

    def test_reject_incomplete_or_mixed_evidence(self):
        e = read_evidence(HERE / "evidence/run-48241882363.json")
        j = next(x for x in e["jobs"] if x["name"].startswith("render ("))
        missing = copy.deepcopy(e)
        del missing["selected_log_events"][str(j["id"])]
        with self.assertRaises(ValueError):
            load_model(missing)
        mixed = copy.deepcopy(e)
        key = str(j["id"])
        mixed["selected_log_events"][key] = mixed["selected_log_events"][key].replace(
            "RESOLUTION: 540x960", "RESOLUTION: 1080x1920")
        with self.assertRaises(ValueError):
            load_model(mixed)


if __name__ == "__main__":
    unittest.main(verbosity=2)
