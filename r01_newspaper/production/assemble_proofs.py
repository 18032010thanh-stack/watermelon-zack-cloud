"""Assemble complete R01 motion proofs; these are not the final narrated film."""
from __future__ import annotations

import argparse
from collections import defaultdict
import json
from pathlib import Path
import subprocess

from common import PROOFS, digest, load_config, selected_frames


def run(command):
    subprocess.run([str(value) for value in command], check=True)


def concatenate(sources, destination):
    listing = destination.with_suffix(".concat.txt")
    lines = []
    for source in sources:
        # ffconcat quotes are distinct from shell quoting; arguments are never a shell command.
        escaped = str(source.resolve()).replace("'", "'\\''")
        lines.append(f"file '{escaped}'\n")
    listing.write_text("".join(lines), encoding="utf-8")
    run(["ffmpeg", "-hide_banner", "-loglevel", "warning", "-y", "-f", "concat", "-safe", "0", "-i", listing,
         "-c", "copy", "-movflags", "+faststart", destination])
    run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-i", destination, "-f", "null", "-"])
    return json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(destination)]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config")
    parser.add_argument("--inputs", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    config, bakes = load_config(args.config)
    if not config.get("assemble", False):
        raise ValueError("This explicit scope does not request assembly")
    output = args.out.resolve()
    output.mkdir(parents=True, exist_ok=True)
    receipts = defaultdict(list)
    for path in args.inputs.rglob("receipt.json"):
        receipt = json.loads(path.read_text(encoding="utf-8"))
        receipt["_directory"] = path.parent.resolve()
        receipts[receipt["job"]["id"]].append(receipt)
    expected_ids = {job["id"] for job in config["jobs"]}
    if set(receipts) != expected_ids:
        raise RuntimeError(f"Artifact job IDs differ from scope: expected {expected_ids}, found {set(receipts)}")
    chosen = {}
    for job_id, candidates in receipts.items():
        identities = {candidate["render_identity"] for candidate in candidates}
        if len(identities) != 1:
            raise RuntimeError(f"Conflicting input identities for retry artifacts: {job_id}")
        candidates.sort(key=lambda candidate: int(candidate.get("run_attempt") or 0), reverse=True)
        newest = int(candidates[0].get("run_attempt") or 0)
        top = [candidate for candidate in candidates if int(candidate.get("run_attempt") or 0) == newest]
        if len({candidate["video_sha256"] for candidate in top}) != 1:
            raise RuntimeError(f"Different media from the same job attempt: {job_id}")
        chosen[job_id] = top[0]
    heads = {receipt["repo_head"] for receipt in chosen.values()}
    if len(heads) != 1:
        raise RuntimeError("Proof shards come from different repository heads")
    groups = defaultdict(list)
    for job in config["jobs"]:
        receipt = chosen[job["id"]]
        expected = selected_frames(job, len(bakes[job["bake"]]["frames"]))
        if receipt["task_id"] != config["task_id"] or receipt["proof"] != job["proof"]:
            raise RuntimeError(f"Wrong task/proof receipt: {job['id']}")
        if receipt["frames"] != expected or receipt["bake_sha256"] != job["bake_sha256"]:
            raise RuntimeError(f"Wrong bake or frames: {job['id']}")
        if receipt["fps"] != config["fps"] or receipt["resolution"] != config["resolution"]:
            raise RuntimeError("Proof reel needs a consistent FPS and resolution")
        video = receipt["_directory"] / receipt["video"]
        if digest(video) != receipt["video_sha256"]:
            raise RuntimeError(f"Artifact video bytes differ from receipt: {job['id']}")
        groups[job["proof"]].append((expected[0], video, receipt))
    products = []
    for proof in PROOFS:
        if proof not in groups:
            continue
        shards = sorted(groups[proof], key=lambda row: row[0])
        if len({row[2]["render_identity"] for row in shards}) != 1:
            raise RuntimeError(f"A proof mixes different render inputs: {proof}")
        file = output / f"R01_{proof}_proof.mp4"
        probe = concatenate([row[1] for row in shards], file)
        stream = next(stream for stream in probe["streams"] if stream["codec_type"] == "video")
        expected_count = sum(row[2]["frame_count"] for row in shards)
        if int(stream["nb_frames"]) != expected_count or stream["r_frame_rate"] != "30/1":
            raise RuntimeError(f"Assembled proof frame count/FPS mismatch: {proof}")
        (output / f"ffprobe_{proof}.json").write_text(json.dumps(probe, indent=2) + "\n", encoding="utf-8")
        products.append({"proof": proof, "file": file.name, "frames": expected_count,
                         "seconds": expected_count / config["fps"], "sha256": digest(file),
                         "render_identity": shards[0][2]["render_identity"]})
    reel = output / "R01_proof_reel.mp4"
    probe = concatenate([output / product["file"] for product in products], reel)
    stream = next(stream for stream in probe["streams"] if stream["codec_type"] == "video")
    if int(stream["nb_frames"]) != sum(product["frames"] for product in products):
        raise RuntimeError("Proof reel frame count mismatch")
    receipt = {"task_id": config["task_id"], "head": next(iter(heads)), "phase": "motion_proof",
               "fps": config["fps"], "resolution": config["resolution"], "proofs": products,
               "reel_file": reel.name, "reel_sha256": digest(reel),
               "audio_status": "SILENT_MOTION_PROOF", "visual_status": "REQUIRES_REVIEW",
               "is_final_film": False, "caption_status": "NOT_ADDED_TO_PROOF"}
    (output / "assembly_receipt.json").write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(receipt, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
