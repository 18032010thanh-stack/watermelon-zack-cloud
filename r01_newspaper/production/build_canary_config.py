"""Prepare the agreed native-resolution settings comparison; never dispatch."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from common import ROOT, digest, load_config


SAMPLES = (
    ("opening", "bakes/opening.json", [31, 103], None),
    ("baker", "bakes/baker.json", [76, 182], None),
    ("climax", "bakes/climax.json", [105, 240], None),
    ("story", "bakes/story/F0831.json", [24], "F0831"),
    ("story", "bakes/story/F2239.json", [16], "F2239"),
)
PRESETS = (
    ("final24_540", "540x960", 24, "final"),
    ("preview16_1080", "1080x1920", 16, "preview"),
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT / "production/canary_candidate.json")
    args = parser.parse_args()
    jobs = []
    for proof, bake, frames, shot_id in SAMPLES:
        for variant, resolution, samples, quality in PRESETS:
            job = dict(id=f"canary_{shot_id or proof}_{variant}", proof=proof,
                       render_variant=variant, bake=bake, bake_sha256=digest(ROOT / bake),
                       frame_list=frames, proof_frames=frames, resolution=resolution,
                       samples=samples, quality=quality)
            if shot_id:
                job["shot_id"] = shot_id
            jobs.append(job)
    config = dict(task_id="r01_newspaper_rebuild", phase="settings_canary", fps=30,
                  resolution="540x960", samples=24, quality="final", dof=0, blur=0,
                  assemble=False, keep_frames=True,
                  scope_note="Draft canary: 8 source samples x 2 native presets. Regenerate bake hashes after the scene owner freezes hand/prop corrections. This script does not publish or dispatch.",
                  jobs=jobs)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(config, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    load_config(args.out)
    print(json.dumps(dict(config=str(args.out), jobs=len(jobs),
                          frames=sum(len(job["frame_list"]) for job in jobs),
                          submitted=False), ensure_ascii=False))


if __name__ == "__main__":
    main()
