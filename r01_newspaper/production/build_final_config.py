"""Plan R01 motion/final ranges and run batches through the unchanged renderer.

This adapter never publishes or dispatches.  The caller supplies an output path;
in particular it does not create final_run_config.json by default.
"""
from __future__ import annotations

import argparse
from collections import defaultdict
import datetime as dt
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import statistics
import subprocess
import sys
import time

from common import (ROOT, AUTHOR_PIN, canonical_digest, digest, load_config,
                    project_path, collect_render_inputs, render_identity, verify_author)

SCHEMA = "r01-final-config/v1"
BLENDER_VERSION = "5.0.1"
EXPECTED_FRAMES = 4646
BRANCH = "r01-newspaper-final-v7"
RISK_CLIPS = [
    ("padlock", "bakes/story/F0282.json", 16, 27, "Imported padlock attachment in the storefront camera"),
    ("paper_pickup", "bakes/story/F0831.json", 21, 42, "Paper transition from table to hand"),
    ("paperboat_release", "bakes/story/F1546.json", 5, 30, "Imported boat first release at 0.35s and landing near 0.85s"),
    ("pool_gag", "bakes/story/F1855.json", 1, 33, "Jump arc, water and costume"),
    ("editor_sips", "bakes/story/F2125.json", 30, 54, "Cup/face/plate contact around local42"),
    ("ticket_handoff", "bakes/story/F2695.json", 14, 31, "Imported ticket handoff at half-shot time"),
    ("ticket_show", "bakes/story/F2739.json", 20, 36, "Ticket grip through the display-pose change"),
    ("dam_climb", "bakes/story/F3487.json", 1, 20, "Changed front camera, arms and both palms on rail"),
    ("torch_juggle", "bakes/story/F3832.json", 1, 25, "One complete 0.8s torch cycle around the hands"),
    ("torch_contact", "bakes/story/F3927.json", 25, 46, "Imported torch reaches curtain at 1.10s and drops"),
    ("hero_looks_down", "bakes/story/F4099.json", 1, 26, "Camera, cliff and backpack"),
    ("dam_reveal", "bakes/story/F4125.json", 1, 36, "Dam geometry and camera"),
    ("climax_wheel", "bakes/climax.json", 54, 85, "Wheel contact through the gate-camera cut"),
    ("climax_flow", "bakes/climax.json", 112, 137, "Water/outlet connection across the next camera cut"),
    ("climax_wet", "bakes/climax.json", 145, 170, "Fire extinction and wet-state transition"),
]


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def percentile(values, fraction=.75):
    values = sorted(values)
    if not values:
        raise ValueError("No timing samples")
    at = (len(values) - 1) * fraction
    lo = math.floor(at)
    hi = math.ceil(at)
    return values[lo] + (values[hi] - values[lo]) * (at - lo)


def input_lock_entry(relative, expected_sha=None):
    source = (ROOT / relative).resolve()
    if not source.is_relative_to(ROOT.parent.resolve()):
        raise ValueError(f"Render dependency leaves the publication repository: {relative}")
    data = source.read_bytes()
    actual = hashlib.sha256(data).hexdigest()
    if expected_sha is not None and actual != expected_sha:
        raise ValueError(f"Input changed while freezing its allowlist: {relative}")
    return {"repo_path": source.relative_to(ROOT.parent.resolve()).as_posix(),
            "sha256": actual, "git_blob_sha1": hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest(),
            "bytes": len(data)}


def verify_workspace_inputs(config):
    """Fail in the single scope job before launching a large render matrix."""
    expected = config["render_input_lock"]
    for entry in expected + config["bake_input_lock"]:
        path = (ROOT.parent / entry["repo_path"]).resolve()
        if not path.is_relative_to(ROOT.parent.resolve()) or not path.is_file() or digest(path) != entry["sha256"]:
            raise ValueError(f"Frozen publication input missing/changed: {entry['repo_path']}")
    actual_r01 = {file.relative_to(ROOT.parent).as_posix()
                  for folder in ("scene", "assets", "graphics") for file in (ROOT / folder).rglob("*")
                  if file.is_file() and "__pycache__" not in file.parts}
    expected_r01 = {entry["repo_path"] for entry in expected if entry["repo_path"].startswith(ROOT.name + "/")}
    if actual_r01 != expected_r01:
        raise ValueError(f"Render input allowlist differs: extra={sorted(actual_r01-expected_r01)}, missing={sorted(expected_r01-actual_r01)}")


def timing_profile(roots, render_profile="author_final"):
    """Use latest supplied evidence group per bake; retain first/following times."""
    latest = {}
    latest_quality = {}
    latest_by_quality = {}
    frames_by_quality = {}
    evidence = []
    for group_index, root in enumerate(roots):
        group = defaultdict(list)
        group_quality = {}
        group_by_quality = defaultdict(list)
        for path in sorted(Path(root).rglob("receipt.json")):
            try:
                receipt = json.loads(path.read_text())
                actual_profile = receipt.get("identity_inputs", {}).get("settings", {}).get("render_profile", "author_final")
                if actual_profile != render_profile:
                    continue
                frames_path = path.parent / "frame_receipts.jsonl"
                if receipt.get("resolution") != "1080x1920" or not frames_path.exists():
                    continue
                rows = [json.loads(line) for line in frames_path.read_text().splitlines() if line.strip()]
                values = [float(row["render_seconds"]) for row in rows]
                if not values or min(values) <= 0:
                    continue
                following = values[1:] or values
                record = {"receipt_path": str(path.resolve()), "receipt_sha256": digest(path),
                          "frame_receipts_sha256": digest(frames_path),
                          "bake": receipt["job"]["bake"], "repo_head": receipt.get("repo_head"),
                          "bake_sha256": receipt["bake_sha256"], "render_identity": receipt["render_identity"],
                          "run_id": receipt.get("run_id"), "frames": receipt["frames"],
                          "quality": receipt["identity_inputs"]["settings"]["quality"],
                          "render_profile": actual_profile,
                          "samples": receipt["identity_inputs"]["settings"]["samples"],
                          "first_frame_seconds": values[0], "following_frame_seconds": values[1:],
                          "frame_seconds_sum": round(sum(values), 6),
                          "wrapper_seconds": receipt.get("render_wall_seconds"),
                          "outside_frame_seconds": round(receipt.get("render_wall_seconds", sum(values)) - sum(values), 6)}
                evidence.append(record)
                group[record["bake"]].extend(following)
                group_quality[record["bake"]] = {"quality": record["quality"], "samples": record["samples"]}
                group_by_quality[(record["bake"], record["quality"], record["samples"])].extend(following)
                measured_frames = frames_by_quality.setdefault(record["bake"], {}).setdefault(record["quality"], [])
                measured_frames.extend({"frame": int(row["frame"]), "seconds": float(row["render_seconds"]),
                                        "first_in_process": index == 0, "samples": record["samples"],
                                        "evidence_group": group_index, "receipt_path": record["receipt_path"],
                                        "bake_sha256": record["bake_sha256"], "repo_head": record["repo_head"]}
                                       for index, row in enumerate(rows))
            except (KeyError, ValueError, OSError):
                continue
        latest.update(group)
        latest_quality.update(group_quality)
        for (bake, quality, samples), values in group_by_quality.items():
            latest_by_quality.setdefault(bake, {})[quality] = {"seconds_p75": round(percentile(values), 6), "samples": samples}
    if not latest:
        raise ValueError("Native 1080 timing evidence is required; no synthetic benchmark fallback")
    return {"schema": "r01-observed-render-timing/v1", "render_profile": render_profile,
            "note": "render_seconds measures bpy.ops.render after scene updates; scene import/build is outside it. First-frame shader work may be included. Each record carries actual quality/samples; prior preview evidence does not measure final/HIGH bloom.",
            "by_bake_seconds_p75": {key: round(percentile(vals), 6) for key, vals in sorted(latest.items())},
            "by_bake_settings": latest_quality,
            "by_bake_quality_measurements": latest_by_quality,
            "by_bake_frame_quality_measurements": frames_by_quality,
            "evidence": evidence}


def source_segments(bake, first, last):
    """Keep proof camera cuts out of a single timing average or render shard."""
    source_start = int(bake["r01"]["source_in_frame"])
    boundaries = {1, len(bake["frames"]) + 1}
    for cut in bake["r01"].get("source_cuts", []):
        local = int(cut) - source_start + 1
        if not 1 <= local <= len(bake["frames"]):
            raise ValueError("Source cut leaves its bake")
        boundaries.add(local)
    ordered = sorted(boundaries)
    return [(max(first, a), min(last, b - 1)) for a, b in zip(ordered, ordered[1:])
            if max(first, a) <= min(last, b - 1)]


def segment_measurement(profile, bake, first, last, target_samples):
    """Prefer final evidence from the newest group in this camera interval."""
    measurements = profile.get("by_bake_frame_quality_measurements", {}).get(bake, {})
    for quality in ("final", "preview"):
        rows = [row for row in measurements.get(quality, []) if first <= row["frame"] <= last]
        if not rows:
            continue
        newest = max(row["evidence_group"] for row in rows)
        rows = [row for row in rows if row["evidence_group"] == newest]
        warm = [row for row in rows if not row["first_in_process"]]
        used = warm or rows
        seconds = percentile([row["seconds"] * target_samples / row["samples"] for row in used])
        return {"seconds": seconds, "quality": quality, "sample_normalized": True,
                "observed_local_frames": [row["frame"] for row in used],
                "evidence_group": newest, "uses_first_frame_when_no_following_evidence": not bool(warm),
                "observed_bake_hashes": sorted({row["bake_sha256"] for row in used}),
                "observed_heads": sorted({row["repo_head"] for row in used if row["repo_head"]})}
    return None


def validate_snapshot(config):
    """Validate immutable range metadata without reading changing workspace bakes."""
    if config.get("schema") != SCHEMA or config.get("fps") != 30:
        raise ValueError("Unsupported final config schema/FPS")
    if not config.get("execution_authorized") or not config.get("final_video_authorized"):
        raise ValueError("Execution authorization is required")
    if config.get("resolution") not in ("540x960", "1080x1920"):
        raise ValueError("Unexpected production resolution")
    if config.get("phase") not in ("motion", "final"):
        raise ValueError("Explicit motion/final phase is required")
    if config["resolution"] != ("1080x1920" if config["phase"] == "final" else "540x960"):
        raise ValueError("Resolution does not match the explicit production phase")
    if config.get("quality") != "final" or int(config.get("samples", 0)) < 24:
        raise ValueError("Final quality and at least the approved native 24 samples are required")
    if config.get("expected_total_frames") != EXPECTED_FRAMES:
        raise ValueError("Source timeline must remain exactly 4646 frames")
    if not config.get("render_input_lock") or not config.get("bake_input_lock"):
        raise ValueError("Publication input allowlists are required")
    if canonical_digest(config["render_input_lock"]) != config.get("render_input_lock_sha256"):
        raise ValueError("Render input allowlist digest mismatch")
    jobs = config.get("jobs", [])
    ids = [job["id"] for job in jobs]
    if not jobs or len(ids) != len(set(ids)):
        raise ValueError("Empty or duplicate job IDs")
    covered = set()
    for job in jobs:
        if not all(c.isalnum() or c in "_-" for c in job["id"]):
            raise ValueError("Unsafe job ID")
        start, end, length = job["start"], job["end"], job["bake_frame_count"]
        if not 1 <= start <= end <= length or job.get("frame_list") is not None:
            raise ValueError(f"Invalid contiguous range: {job['id']}")
        first = job["bake_source_in_frame"] + start - 1
        stop = job["bake_source_in_frame"] + end
        if job["source_in_frame"] != first or job["source_out_frame_exclusive"] != stop:
            raise ValueError(f"Source/bake range mismatch: {job['id']}")
        if not 0 <= first < stop <= EXPECTED_FRAMES:
            raise ValueError("Job leaves source timeline")
        frame_set = set(range(first, stop))
        if covered.intersection(frame_set):
            raise ValueError("Overlapping source frames")
        covered.update(frame_set)
        if len(job.get("bake_sha256", "")) != 64 or len(job.get("expected_render_identity", "")) != 64:
            raise ValueError("Missing bake/render identity")
    if len(covered) != config.get("selected_total_frames"):
        raise ValueError("Selected frame count mismatch")
    if config["phase"] == "final" and covered != set(range(EXPECTED_FRAMES)):
        raise ValueError("Final config must cover every source frame exactly once")
    if config["phase"] == "motion" and config.get("assemble"):
        raise ValueError("Risk motion config must not auto-assemble a final film")
    batch_ids = [b["id"] for b in config.get("batches", [])]
    batch_jobs = [jid for b in config.get("batches", []) for jid in b["jobs"]]
    if len(batch_ids) != len(set(batch_ids)) or sorted(batch_jobs) != sorted(ids):
        raise ValueError("Batches must assign every job exactly once")
    if not batch_ids:
        raise ValueError("Runner batches are required")
    dispatched = config.get("dispatch_job_ids", ids)
    if not dispatched or len(dispatched) != len(set(dispatched)) or not set(dispatched).issubset(ids):
        raise ValueError("Dispatch subset must explicitly name unique existing jobs")
    if set(dispatched) != set(ids) and config.get("assemble"):
        raise ValueError("A targeted render cannot auto-assemble absent historical artifacts on GitHub")
    return config


def build(args):
    source = json.loads(args.source_config.read_text())
    bake_paths = sorted({job["bake"] for job in source["jobs"]})
    bakes = {rel: json.loads(project_path(rel).read_text()) for rel in bake_paths}
    source_ranges = []
    for rel, bake in bakes.items():
        meta = bake["r01"]
        first, length = int(meta["source_in_frame"]), len(bake["frames"])
        if bake["fps"] != 30 or meta.get("source_out_frame_exclusive", first + length) != first + length:
            raise ValueError(f"Bake/source mismatch: {rel}")
        source_ranges.append((first, first + length, rel))
    cursor = 0
    for first, stop, rel in sorted(source_ranges):
        if first != cursor:
            raise ValueError(f"Source gap/overlap at {cursor}: {rel}")
        cursor = stop
    if cursor != EXPECTED_FRAMES:
        raise ValueError("Source config must identify all 103 bakes / 4646 frames")
    profile = timing_profile(args.timing_root, args.render_profile)
    observed = profile["by_bake_seconds_p75"]
    by_set = defaultdict(list)
    final_by_set = defaultdict(list)
    final_values = []
    for rel, measurements in profile["by_bake_quality_measurements"].items():
        if rel in bakes:
            meta = bakes[rel]["r01"]
            set_key = meta.get("set_variant", meta["proof"])
            if "preview" in measurements:
                by_set[set_key].append(measurements["preview"]["seconds_p75"])
            if "final" in measurements:
                measurement = measurements["final"]
                # Normalize measured final times directly to the requested
                # samples. No preview/final ratio is needed for these data.
                seconds = measurement["seconds_p75"] * args.samples / measurement["samples"]
                final_by_set[set_key].append(seconds)
                final_values.append(seconds)
    preview_values = [measurements["preview"]["seconds_p75"] for measurements in profile["by_bake_quality_measurements"].values() if "preview" in measurements]
    fallback = percentile(preview_values) if preview_values else percentile(list(observed.values()))
    paired_ratios = []
    ratios_by_set = defaultdict(list)
    for rel, measurements in profile["by_bake_quality_measurements"].items():
        if "final" in measurements and "preview" in measurements and rel in bakes:
            final, preview = measurements["final"], measurements["preview"]
            ratio = (final["seconds_p75"] / final["samples"]) / (preview["seconds_p75"] / preview["samples"])
            ratio = max(1.0, ratio)
            paired_ratios.append(ratio)
            meta = bakes[rel]["r01"]
            ratios_by_set[meta.get("set_variant", meta["proof"])].append(ratio)
    if not paired_ratios and not final_values:
        raise ValueError("Actual native final-quality timing evidence is required; an unmeasured preview-to-final factor is not accepted")
    global_final_factor = percentile(paired_ratios) if paired_ratios else None
    final_fallback = percentile(final_values) if final_values else None
    set_final_factors = {key: percentile(values) for key, values in ratios_by_set.items()}
    config = {"schema": SCHEMA, "task_id": args.task_id or ("r01_final_v7" if args.phase == "final" else "r01_motion_risks_v7"),
              "phase": args.phase, "execution_authorized": True, "final_video_authorized": True,
              "authorization_basis": "Current user request authorizes final video and three review passes; publication remains controlled by the parent task.",
              "visual_status": "NOT_REVIEWED", "user_approved": False,
              "review_passes": {"1_stills": "NOT_REVIEWED", "2_all_native_motion": "NOT_REVIEWED", "3_complete_final_cut": "NOT_REVIEWED"},
              "fps": 30, "resolution": "1080x1920" if args.phase == "final" else "540x960",
              "samples": args.samples, "quality": "final", "dof": 0, "blur": 0,
              "render_profile": args.render_profile,
              "assemble": args.phase == "final", "assembly_kind": "story", "keep_frames": False,
              "artifact_keep_proof_frames": args.phase == "final", "expected_total_frames": EXPECTED_FRAMES,
              "source_duration_seconds": EXPECTED_FRAMES / 30,
              "audio_mode": "separate_local_mux_after_audio_cue_hash_freeze",
              "runtime": {"blender_version": BLENDER_VERSION, "author_pin": AUTHOR_PIN,
                          "v10_pin": "b5d3ff6b1523d6359217b9a5a182f50ab5b4d3aa",
                          "blender_archive_sha256": "8019580ee1b7262e505f4196a00237ccf743c88d205b38d34201510676e60b09",
                          "branch": args.branch, "runner": "ubuntu-24.04", "max_parallel": 20,
                          "timeout_minutes": 45, "fail_fast": False},
              "planning": {"max_batch_seconds": args.batch_seconds, "runner_setup_seconds": 90,
                           "per_render_process_overhead_seconds": 25,
                           "quality_timing_mode": "paired_preview_final" if paired_ratios else "measured_final_only",
                           "prior_preview_to_final_quality_factor": round(global_final_factor, 6) if global_final_factor is not None else None,
                           "per_set_preview_to_final_factors": {key: round(value, 6) for key, value in set_final_factors.items()},
                           "observed_final_quality_factor": 1.0,
                           "motion_resolution_factor": .55,
                           "basis": "Observed native final frame p75 within each source camera cut when available. Proof bakes split at source cuts before time-based sharding. If paired final/preview evidence exists, an observed p75 quality ratio can convert prior preview times. Without paired evidence, unmeasured shots use actual final-quality p75 in the same set or the global final fallback; no preview ratio is invented or required. Timings include scene/runner differences and remain estimates when scene inputs differ. Samples changes and the motion540 factor0.55 are planning inferences. 20 is a concurrency cap, not guaranteed slots.",
                           "timing_evidence_sha256": canonical_digest(profile)},
              "jobs": [], "batches": []}
    author = verify_author(args.author_root)
    input_snapshot = collect_render_inputs()
    config["author_source"] = author
    if args.phase == "final":
        clips = [{"id": bakes[rel]["r01"].get("shot_id", bakes[rel]["r01"]["proof"]),
                  "bake": rel, "start": 1, "end": len(bakes[rel]["frames"]), "reason": "Entire source interval"}
                 for _, _, rel in sorted(source_ranges)]
    elif args.risk_spec:
        clips = json.loads(args.risk_spec.read_text())["clips"]
    else:
        clips = [dict(zip(("id", "bake", "start", "end", "reason"), values)) for values in RISK_CLIPS]
    config["clips"] = clips
    layout = json.loads(args.reuse_layout.read_text()) if args.reuse_layout else None
    if layout:
        validate_snapshot(layout)
        if layout["phase"] != args.phase or layout["task_id"] != config["task_id"]:
            raise ValueError("Reuse layout must retain phase/task identity")
        clips = layout["clips"]
        config["clips"] = clips
    for clip in clips:
        rel = clip["bake"]
        bake = bakes[rel]
        meta = bake["r01"]
        value = observed.get(rel)
        timing_basis = "same_bake_path_prior_native_preview_scene_may_have_changed"
        if value is None:
            value = percentile(by_set[meta.get("set_variant", meta["proof"])]) if by_set[meta.get("set_variant", meta["proof"])] else fallback
            timing_basis = "set_or_global_fallback"
        measured_settings = profile["by_bake_settings"].get(rel, {})
        if global_final_factor is None and measured_settings.get("quality") != "final":
            set_key = meta.get("set_variant", meta["proof"])
            value = percentile(final_by_set[set_key]) if final_by_set[set_key] else final_fallback
            timing_basis = "measured_final_set_or_global_fallback_no_preview_ratio"
            quality_factor = 1.0
            sample_factor = 1.0  # final fallback values are already normalized.
        else:
            quality_factor = (1.0 if measured_settings.get("quality") == "final" else
                              set_final_factors.get(meta.get("set_variant", meta["proof"]), global_final_factor))
            sample_factor = args.samples / measured_settings.get("samples", 24)
        resolution_factor = .55 if args.phase == "motion" else 1
        fallback_seconds = value * quality_factor * sample_factor * resolution_factor
        segments = []
        for cut_start, cut_end in source_segments(bake, 1, len(bake["frames"])):
            segment_start, segment_end = max(cut_start, clip["start"]), min(cut_end, clip["end"])
            if segment_start > segment_end:
                continue
            measured = segment_measurement(profile, rel, cut_start, cut_end, args.samples)
            if measured and measured["quality"] == "preview" and global_final_factor is None:
                # A preview observation cannot establish a final cost without
                # paired evidence. Keep the real final-only fallback instead.
                measured = None
            seconds = fallback_seconds
            segment_basis = timing_basis
            factor = quality_factor
            if measured:
                factor = (1.0 if measured["quality"] == "final" else
                          set_final_factors.get(meta.get("set_variant", meta["proof"]), global_final_factor))
                seconds = measured["seconds"] * factor * resolution_factor
                segment_basis = "same_source_cut_observed_" + measured["quality"] + "_scene_may_have_changed"
            segments.append({"start": segment_start, "end": segment_end, "seconds": seconds,
                             "camera_cut_start": cut_start, "camera_cut_end": cut_end,
                             "timing_basis": segment_basis, "quality_factor": factor,
                             "measurement": measured})
        if layout:
            spans = [(job["start"], job["end"], job["id"]) for job in layout["jobs"] if job["clip_id"] == clip["id"]]
        else:
            # Fill normal chunks to the budget; pool small final tails with other
            # shots. Never merge a fast proof camera cut into a slow one.
            spans = []
            for segment in segments:
                chunk = max(1, int((args.batch_seconds - 90 - 25) / segment["seconds"]))
                spans.extend((first, min(first + chunk - 1, segment["end"]), None)
                             for first in range(segment["start"], segment["end"] + 1, chunk))
        for first, last, existing_id in spans:
            timing_segments = []
            for segment in segments:
                a, b = max(first, segment["start"]), min(last, segment["end"])
                if a <= b:
                    timing_segments.append({"start": a, "end": b,
                                            "camera_cut_start": segment["camera_cut_start"],
                                            "camera_cut_end": segment["camera_cut_end"],
                                            "estimated_frame_seconds": round(segment["seconds"], 6),
                                            "basis": segment["timing_basis"],
                                            "quality_factor": segment["quality_factor"],
                                            "measurement": segment["measurement"]})
            frame_cost = sum((s["end"] - s["start"] + 1) * s["estimated_frame_seconds"] for s in timing_segments)
            job = {"id": existing_id or f"{args.phase}_{clip['id']}_{first:04d}_{last:04d}",
                   "clip_id": clip["id"], "proof": meta["proof"], "bake": rel,
                   "bake_sha256": digest(project_path(rel)), "start": first, "end": last,
                   "bake_frame_count": len(bake["frames"]), "bake_source_in_frame": meta["source_in_frame"],
                   "source_in_frame": meta["source_in_frame"] + first - 1,
                   "source_out_frame_exclusive": meta["source_in_frame"] + last,
                   "estimated_frame_seconds": round(frame_cost / (last - first + 1), 3),
                   "estimated_slowest_frame_seconds": round(max(s["estimated_frame_seconds"] for s in timing_segments), 3),
                   "timing_segments": timing_segments,
                   "estimated_seconds": round(25 + frame_cost, 3)}
            if meta["proof"] == "story":
                job.update(shot_id=meta["shot_id"], set_variant=meta["set_variant"])
            identity, identity_inputs, _ = render_identity(config, job, author, input_snapshot=input_snapshot)
            job["expected_render_identity"] = identity
            inputs_hash = canonical_digest(identity_inputs["render_inputs"])
            if "render_inputs_sha256" not in config:
                config["render_inputs_sha256"] = inputs_hash
                config["render_input_lock"] = [input_lock_entry(relative, value)
                                               for relative, value in sorted(identity_inputs["render_inputs"].items())]
                config["render_input_lock_sha256"] = canonical_digest(config["render_input_lock"])
            elif config["render_inputs_sha256"] != inputs_hash:
                raise ValueError("Render input files changed while config was being frozen")
            config["jobs"].append(job)
    config["jobs"].sort(key=lambda job: job["source_in_frame"])
    if layout:
        config["batches"] = layout["batches"]
        costs = {job["id"]: job["estimated_seconds"] for job in config["jobs"]}
        for batch in config["batches"]:
            batch["estimated_seconds"] = round(90 + sum(costs[job_id] for job_id in batch["jobs"]), 3)
    else:
        # Best-fit packing removes runner/cache startup for small independent shots.
        bins = []
        for job in sorted(config["jobs"], key=lambda j: (-j["estimated_seconds"], j["source_in_frame"])):
            choices = [batch for batch in bins if batch["estimated_seconds"] + job["estimated_seconds"] <= args.batch_seconds]
            batch = max(choices, key=lambda b: b["estimated_seconds"]) if choices else None
            if batch is None:
                batch = {"id": f"{args.phase}_batch_{len(bins)+1:03d}", "jobs": [], "estimated_seconds": 90}
                bins.append(batch)
            batch["jobs"].append(job["id"])
            batch["estimated_seconds"] = round(batch["estimated_seconds"] + job["estimated_seconds"], 3)
        config["batches"] = bins
    config["selected_total_frames"] = sum(job["end"] - job["start"] + 1 for job in config["jobs"])
    config["bake_input_lock"] = [input_lock_entry(relative) for relative in sorted({job["bake"] for job in config["jobs"]})]
    if args.only_job or args.only_clip:
        if not layout:
            raise ValueError("Targeted replacement requires --reuse-layout to preserve every shard boundary")
        requested_jobs = set(args.only_job or [])
        requested_clips = set(args.only_clip or [])
        if requested_jobs - {job["id"] for job in config["jobs"]} or requested_clips - {clip["id"] for clip in clips}:
            raise ValueError("Unknown targeted job/clip")
        config["dispatch_job_ids"] = [job["id"] for job in config["jobs"]
                                      if job["id"] in requested_jobs or job["clip_id"] in requested_clips]
        config["assemble"] = False
        config["targeted_replacement_note"] = "Render only listed jobs. Local final assembly requires a complete explicit selection/replacement map for every source frame."
    else:
        config["dispatch_job_ids"] = [job["id"] for job in config["jobs"]]
    validate_snapshot(config)
    verify_workspace_inputs(config)
    write_json(args.out, config)
    # Also exercise the existing renderer's bake/FPS/whole-timeline checks.
    load_config(args.out)
    summary = {"config": str(args.out.resolve()), "config_sha256": digest(args.out),
               "task_id": config["task_id"], "phase": config["phase"], "bakes": len({j["bake"] for j in config["jobs"]}),
               "logical_clips": len(clips), "render_processes": len(config["jobs"]), "runner_batches": len(config["batches"]),
               "dispatched_render_processes": len(config["dispatch_job_ids"]),
               "dispatched_runner_batches": sum(bool(set(b["jobs"]).intersection(config["dispatch_job_ids"])) for b in config["batches"]),
               "dispatched_frames": sum(job["end"] - job["start"] + 1 for job in config["jobs"] if job["id"] in config["dispatch_job_ids"]),
               "frames": config["selected_total_frames"], "fps": 30, "resolution": config["resolution"],
               "samples": config["samples"], "quality": config["quality"], "max_parallel": 20,
               "estimated_batch_seconds_min": min(b["estimated_seconds"] for b in config["batches"]),
               "estimated_batch_seconds_max": max(b["estimated_seconds"] for b in config["batches"]),
               "estimated_total_runner_hours": round(sum(b["estimated_seconds"] for b in config["batches"]) / 3600, 3),
               "required_waves_at_256_batches": math.ceil(sum(bool(set(b["jobs"]).intersection(config["dispatch_job_ids"])) for b in config["batches"]) / 256),
               "warning": "Planning estimate from prior native final/preview evidence by source camera cut. Current frozen scene runtime remains unmeasured until native review. This is not an ETA. Config must be captured with exactly these current bakes/scene files.",
               "execution_authorized": True, "visual_status": "NOT_REVIEWED", "trigger_file_created": args.out.name == "final_run_config.json"}
    write_json(args.out.with_suffix(".summary.json"), summary)
    write_json(args.out.with_suffix(".timing.json"), profile)
    print(json.dumps(summary, indent=2))


def plan(args):
    config, _ = load_config(args.config)
    validate_snapshot(config)
    verify_workspace_inputs(config)
    dispatched = set(config.get("dispatch_job_ids", [job["id"] for job in config["jobs"]]))
    batches = [batch for batch in config["batches"] if dispatched.intersection(batch["jobs"])]
    if len(batches) > 256:
        raise ValueError(f"This master has {len(batches)} active batches. Create an explicit wave of at most 256 batches before dispatch.")
    result = {"matrix": json.dumps({"include": [{"id": batch["id"]} for batch in batches]}, separators=(",", ":")),
              "assemble": str(bool(config["assemble"])).lower(), "task_id": config["task_id"]}
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as file:
            file.write("".join(f"{key}={value}\n" for key, value in result.items()))
    print(json.dumps({"task_id": config["task_id"], "batches": len(batches),
                      "jobs": len(dispatched), "frames": sum(job["end"] - job["start"] + 1 for job in config["jobs"] if job["id"] in dispatched),
                      "assemble": config["assemble"], "visual_status": config["visual_status"]}))


def run_batch(args):
    config, _ = load_config(args.config)
    validate_snapshot(config)
    verify_workspace_inputs(config)
    batch = next(batch for batch in config["batches"] if batch["id"] == args.batch)
    jobs = {job["id"]: job for job in config["jobs"]}
    dispatched = set(config.get("dispatch_job_ids", jobs))
    batch_jobs = [job_id for job_id in batch["jobs"] if job_id in dispatched]
    if not batch_jobs:
        raise ValueError("This batch has no explicitly dispatched jobs")
    author = verify_author(args.author_root)
    input_snapshot = collect_render_inputs()
    for job_id in batch_jobs:
        if render_identity(config, jobs[job_id], author, input_snapshot=input_snapshot)[0] != jobs[job_id]["expected_render_identity"]:
            raise ValueError(f"Frozen scene/render identity changed: {job_id}")
    args.out.mkdir(parents=True, exist_ok=True)
    receipt = {"schema": "r01-final-batch/v1", "batch": args.batch, "task_id": config["task_id"],
               "config_sha256": digest(args.config), "repo_head": os.environ.get("GITHUB_SHA"),
               "run_id": os.environ.get("GITHUB_RUN_ID"), "run_attempt": os.environ.get("GITHUB_RUN_ATTEMPT"),
               "started_at": dt.datetime.now(dt.timezone.utc).isoformat(), "jobs": [], "visual_status": "NOT_REVIEWED"}
    failures = []
    for job_id in batch_jobs:
        output = args.out / job_id
        started = time.monotonic()
        result = subprocess.run([sys.executable, str(ROOT / "production/render_job.py"),
                                 "--config", str(args.config.resolve()), "--job", job_id,
                                 "--author-root", str(args.author_root.resolve()), "--out", str(output.resolve()),
                                 "--blender", args.blender])
        if result.returncode == 0 and not config.get("artifact_keep_proof_frames", False):
            # Only disposable proof copies from this completed invocation; MP4 keeps every frame.
            shutil.rmtree(output / "proof", ignore_errors=True)
        if result.returncode:
            failures.append(job_id)
        receipt["jobs"].append({"id": job_id, "returncode": result.returncode,
                                "wall_seconds": round(time.monotonic() - started, 3)})
        write_json(args.out / "batch_receipt.json", receipt)
    receipt.update(finished_at=dt.datetime.now(dt.timezone.utc).isoformat(), failed_jobs=failures,
                   status="FAILED" if failures else "COMPLETED_TECHNICAL_ONLY")
    write_json(args.out / "batch_receipt.json", receipt)
    if failures:
        raise SystemExit(1)


def verify_tree(args):
    config = validate_snapshot(json.loads(args.config.read_text()))
    output = subprocess.check_output(["git", "-C", str(args.repo), "ls-tree", "-r", "-z", "--full-tree", args.tree])
    entries = {}
    for row in output.decode().split("\0"):
        if row:
            header, relative = row.split("\t", 1)
            mode, kind, value = header.split()
            entries[relative] = (mode, kind, value)
    failures = []
    locks = config["render_input_lock"] + config["bake_input_lock"]
    for entry in locks:
        got = entries.get(entry["repo_path"])
        if got is None or got[1:] != ("blob", entry["git_blob_sha1"]) or got[0] not in ("100644", "100755"):
            failures.append({"path": entry["repo_path"], "expected_blob": entry["git_blob_sha1"], "actual": got})
    # The renderer hashes every file in these three folders, including credits.
    prefixes = tuple(ROOT.name + "/" + folder + "/" for folder in ("scene", "assets", "graphics"))
    expected_paths = {entry["repo_path"] for entry in config["render_input_lock"]}
    extras = sorted(path for path in entries if path.startswith(prefixes) and "/__pycache__/" not in path and path not in expected_paths)
    if extras:
        failures.append({"unexpected_render_inputs_in_tree": extras})
    report = {"config_sha256": digest(args.config), "tree": args.tree, "inputs_checked": len(locks),
              "status": "PASS" if not failures else "FAIL", "failures": failures}
    write_json(args.out, report)
    print(json.dumps({"tree": args.tree, "inputs_checked": len(locks), "status": report["status"], "failure_count": len(failures)}))
    if failures:
        raise SystemExit(2)


def wave(args):
    config = validate_snapshot(json.loads(args.config.read_text()))
    verify_workspace_inputs(config)
    if not 1 <= args.batch_cap <= 256:
        raise ValueError("Each dispatch permits at most 256 batches")
    active = set(config.get("dispatch_job_ids", [job["id"] for job in config["jobs"]]))
    batches = [batch for batch in config["batches"] if active.intersection(batch["jobs"])]
    count = math.ceil(len(batches) / args.batch_cap)
    if not 1 <= args.index <= count:
        raise ValueError(f"Wave index must be 1..{count}")
    selected = batches[(args.index-1)*args.batch_cap:args.index*args.batch_cap]
    config["dispatch_job_ids"] = [job_id for batch in selected for job_id in batch["jobs"] if job_id in active]
    config["assemble"] = bool(config.get("assemble") and len(config["dispatch_job_ids"]) == len(config["jobs"]))
    config["wave"] = {"index": args.index, "count": count, "batch_cap": args.batch_cap,
                      "batch_ids": [batch["id"] for batch in selected], "master_config_sha256": digest(args.config),
                      "input_identity_policy": "All planned waves preserve the master scene/assets/bakes/settings identities. Publish the next wave only after the preceding run completes or targeted infrastructure recovery finishes; do not overlap waves."}
    validate_snapshot(config)
    write_json(args.out, config)
    load_config(args.out)
    print(json.dumps({"config": str(args.out.resolve()), "config_sha256": digest(args.out),
                      "wave": args.index, "waves": count, "runner_batches": len(selected),
                      "render_jobs": len(config["dispatch_job_ids"]), "assemble": config["assemble"],
                      "max_parallel": 20, "trigger_file_created": args.out.name == "final_run_config.json"}))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    build_parser = sub.add_parser("build")
    build_parser.add_argument("--source-config", type=Path, required=True)
    build_parser.add_argument("--timing-root", type=Path, action="append", required=True)
    build_parser.add_argument("--author-root", type=Path, required=True)
    build_parser.add_argument("--phase", choices=["motion", "final"], required=True)
    build_parser.add_argument("--out", type=Path, required=True)
    build_parser.add_argument("--task-id")
    build_parser.add_argument("--branch", default=BRANCH)
    build_parser.add_argument("--render-profile", choices=["author_final", "screen_trace_off", "shadow_budget_1_6"], default="author_final")
    build_parser.add_argument("--samples", type=int, default=24)
    build_parser.add_argument("--batch-seconds", type=int, default=1500)
    build_parser.add_argument("--risk-spec", type=Path)
    build_parser.add_argument("--reuse-layout", type=Path)
    build_parser.add_argument("--only-job", action="append")
    build_parser.add_argument("--only-clip", action="append")
    build_parser.set_defaults(func=build)
    plan_parser = sub.add_parser("plan")
    plan_parser.add_argument("--config", type=Path, required=True)
    plan_parser.set_defaults(func=plan)
    batch_parser = sub.add_parser("run-batch")
    batch_parser.add_argument("--config", type=Path, required=True)
    batch_parser.add_argument("--batch", required=True)
    batch_parser.add_argument("--author-root", type=Path, required=True)
    batch_parser.add_argument("--out", type=Path, required=True)
    batch_parser.add_argument("--blender", default="blender")
    batch_parser.set_defaults(func=run_batch)
    tree_parser = sub.add_parser("verify-tree")
    tree_parser.add_argument("--config", type=Path, required=True)
    tree_parser.add_argument("--repo", type=Path, required=True)
    tree_parser.add_argument("--tree", required=True)
    tree_parser.add_argument("--out", type=Path, required=True)
    tree_parser.set_defaults(func=verify_tree)
    wave_parser = sub.add_parser("wave")
    wave_parser.add_argument("--config", type=Path, required=True)
    wave_parser.add_argument("--index", type=int, required=True)
    wave_parser.add_argument("--batch-cap", type=int, default=256)
    wave_parser.add_argument("--out", type=Path, required=True)
    wave_parser.set_defaults(func=wave)
    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
