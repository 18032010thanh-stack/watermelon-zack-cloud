"""Deterministic watcher tests; no network, no new render or workflow."""
import unittest
from watch_actions import list_all, watch

BASE = "https://example.invalid/run"


def job(i, status, conclusion=None):
    return {"id": i, "status": status, "conclusion": conclusion, "name": f"job-{i}"}


def artifact(i, expired=False):
    return {"id": i, "name": f"shot-{i}", "created_at": f"2026-12-09T01:00:{i % 60:02d}Z", "expired": expired}


def simulate(states, limit=600, allow_failed=False):
    clock = [0]
    lines = []
    calls = []

    def get(url):
        i = min(clock[0] // 60, len(states) - 1)
        state, conclusion, jobs, artifacts = states[i]
        calls.append((clock[0], url))
        if url == BASE:
            return {"status": state, "conclusion": conclusion, "html_url": BASE}
        if "/jobs?" in url:
            return {"total_count": len(jobs), "jobs": jobs}
        if "/artifacts?" in url:
            return {"total_count": len(artifacts), "artifacts": artifacts}
        raise AssertionError(url)

    def emit(line):
        lines.append((clock[0], line))

    def sleep(seconds):
        clock[0] += seconds

    result = watch(BASE, get, limit=limit, now=lambda: clock[0], sleep=sleep, emit=emit, allow_failed=allow_failed)
    return result, lines, calls


class WatchTests(unittest.TestCase):
    def test_first_and_next_poll_and_terminal_artifact(self):
        states = [
            ("in_progress", None, [job(1, "completed", "success"), job(2, "in_progress")], [artifact(1)]),
            ("in_progress", None, [job(1, "completed", "success"), job(2, "completed", "failure")], [artifact(1), artifact(2)]),
            ("completed", "failure", [job(1, "completed", "success"), job(2, "completed", "failure")], [artifact(1), artifact(2), artifact(3)]),
        ]
        result, lines, calls = simulate(states)
        self.assertEqual(result, 1)
        self.assertEqual([t for t, s in lines if "ARTIFACT_READY" in s], [0, 60, 120])
        self.assertEqual([t for t, s in lines if "JOB_ATTENTION" in s], [60])
        self.assertEqual(len(calls), 9)

    def test_unchanged_and_expired(self):
        s = ("in_progress", None, [job(1, "in_progress")], [artifact(2, True)])
        result, lines, _ = simulate([s], limit=180)
        self.assertEqual(result, 2)
        self.assertEqual(len([s for _, s in lines if s.startswith("Jobs completed")]), 1)
        self.assertFalse(any("ARTIFACT_READY" in s for _, s in lines))

    def test_completed_on_first_poll(self):
        result, lines, _ = simulate([("completed", "success", [job(1, "completed", "success")], [artifact(1)])])
        self.assertEqual(result, 0)
        self.assertTrue(any("ARTIFACT_READY" in s for _, s in lines))

    def test_allow_failed_compatibility(self):
        state = [("completed", "failure", [job(1, "completed", "failure")], [])]
        self.assertEqual(simulate(state, allow_failed=True)[0], 0)
        self.assertEqual(simulate(state)[0], 1)

    def test_pagination(self):
        def get(url):
            page = int(url.rsplit("=", 1)[1])
            return {"total_count": 103, "artifacts": [artifact(i) for i in (range(100) if page == 1 else range(100, 103))]}
        self.assertEqual(len(list_all(get, BASE, "artifacts")), 103)

    def test_incomplete_page(self):
        with self.assertRaises(ValueError):
            list_all(lambda url: {"total_count": 1, "jobs": []}, BASE, "jobs")


if __name__ == "__main__":
    unittest.main()
