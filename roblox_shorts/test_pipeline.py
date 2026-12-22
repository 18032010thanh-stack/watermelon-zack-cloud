import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import pipeline


class RenderRecoveryTest(unittest.TestCase):
    def test_assembly_orders_artifacts_by_range_instead_of_directory(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            bakes = root / "baked"
            bakes.mkdir()
            parts = root / "parts"
            output = root / "delivery"
            shots = [{"name": f"shot_{index}", "frames": 1} for index in range(12)]
            manifest = {"episode": "ep01", "shots": shots, "frames": 12, "fps": 30}
            (bakes / "manifest.json").write_text(json.dumps(manifest))
            commands = []
            for job in pipeline.ranges(manifest):
                index = job["index"]
                folder = parts / f"shorts-part-{index}"
                folder.mkdir(parents=True)
                receipt = dict(job, render_seconds=1)
                (folder / f"{index:03d}.json").write_text(json.dumps(receipt))

            def capture_concat(*command):
                path = Path(command[command.index("-i") + 1])
                commands.extend(path.read_text().splitlines())
                Path(command[-1]).touch()

            probe = {"width": 1080, "height": 1920, "r_frame_rate": "30/1", "nb_read_frames": "12"}
            with patch.object(pipeline, "run", side_effect=capture_concat), \
                 patch.object(pipeline, "info", return_value=probe), \
                 patch.object(pipeline, "add_audio"):
                pipeline.assemble(parts, bakes, output)

            self.assertEqual(
                commands,
                [f"file '{parts / f'shorts-part-{index}' / f'{index:03d}.mp4'}'" for index in range(12)],
            )

    def test_repair_of_one_range_retains_other_ranges_in_the_same_shot(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            bakes, previous = root / "baked", root / "previous"
            manifest = {"episode": "ep02", "shots": [{"name": "race", "frames": 150}], "frames": 150}
            for folder in (bakes, previous):
                folder.mkdir()
                (folder / "manifest.json").write_text(json.dumps(manifest))
                (folder / "race.json").write_text("{}")
            request = root / "request.json"
            request.write_text(json.dumps({"episode": "ep02", "previous_run": 1, "repair_ranges": [1]}))
            outputs = root / "outputs"
            with patch.dict(os.environ, {"GITHUB_OUTPUT": str(outputs)}):
                pipeline.plan(bakes, request, previous)

            values = dict(line.split("=", 1) for line in outputs.read_text().splitlines())
            self.assertEqual([job["index"] for job in json.loads(values["matrix"])["include"]], [1])
            self.assertEqual([job["index"] for job in pipeline.json_from(bakes / "reuse.json")], [0])

    def test_assembly_can_reuse_exact_ranges_from_distinct_runs(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            bakes = root / "bakes"
            primary, fallback, replacement = (root / name for name in ("primary", "fallback", "replacement"))
            shots = [{"name": name, "frames": 1} for name in ("keep", "fix", "loading")]
            manifest = {"episode": "ep01", "shots": shots, "frames": 3, "fps": 30}
            for folder in (bakes, primary, fallback, replacement):
                folder.mkdir()
                (folder / "manifest.json").write_text(json.dumps(manifest))
                for shot in shots:
                    (folder / f"{shot['name']}.json").write_text("{}")
            (primary / "loading.json").write_text('{"old":true}')
            request = root / "request.json"
            request.write_text(json.dumps({"episode": "ep01", "previous_run": 1,
                "fallback_run": 2, "fallback_ranges": [0], "replacement_run": 3,
                "replacement_ranges": [2], "assemble_only": True}))
            with patch.dict(os.environ, {"GITHUB_OUTPUT": str(root / "outputs")}):
                pipeline.plan(bakes, request, primary, replacement, fallback)

            parts = root / "parts"
            previous_parts = root / "previous-parts"
            for run in (1, 2, 3):
                for job in pipeline.ranges(manifest):
                    filename = previous_parts / str(run) / f"shorts-part-{job['index']}" / f"{job['index']:03d}"
                    filename.parent.mkdir(parents=True)
                    filename.with_suffix(".json").write_text(json.dumps(job))
                    filename.with_suffix(".mp4").write_text(str(run))
                    (filename.parent / (filename.name + "-proof.png")).touch()
            pipeline.restore_reused_ranges(parts, bakes, previous_parts)
            self.assertEqual([p.read_text() for p in sorted(parts.rglob("*.mp4"))], ["2", "1", "3"])
