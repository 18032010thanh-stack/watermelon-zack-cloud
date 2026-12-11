#!/usr/bin/env python3
"""Task-specific request validation; does not replace V10 control tools."""
import hashlib
import json
from pathlib import Path
import re

TASK_ID = "stair-forward-ep01-20261211"
FRAME_COUNT = 1107
EXECUTION_KEYS = {"request_id", "stage", "matrix", "max_parallel", "ops"}
ID_PATTERN = re.compile(r"[a-z0-9][a-z0-9_-]{0,63}")

def digest_bytes(raw):
    return hashlib.sha256(raw).hexdigest()

def json_digest(value):
    return digest_bytes(json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode())

def load_request(path):
    path = Path(path)
    raw = path.read_bytes()
    cfg = json.loads(raw)
    if cfg.get("task_id") != TASK_ID:
        raise ValueError("Unexpected current task ID")
    request_id = cfg.get("request_id", "")
    if not isinstance(request_id, str) or not ID_PATTERN.fullmatch(request_id):
        raise ValueError("Invalid request_id")
    stage = cfg.get("stage")
    if stage not in {"stills", "motion", "preview", "final", "recovery"}:
        raise ValueError("Unknown stage")
    if cfg.get("frame_count") != FRAME_COUNT or cfg.get("fps") != 30:
        raise ValueError("Reference frame_count/FPS must remain 1107/30")
    width, height = cfg.get("width"), cfg.get("height")
    if (not isinstance(width, int) or not isinstance(height, int) or width < 270
        or width > 2160 or width % 2 or height % 2 or height * 9 != width * 16):
        raise ValueError("Require an even-size 9:16 raster within the task limits")
    parallel = cfg.get("max_parallel", 1)
    if not isinstance(parallel, int) or not 1 <= parallel <= 16:
        raise ValueError("max_parallel must be 1..16 for this task request")
    matrix = cfg.get("matrix")
    if not isinstance(matrix, list) or not 1 <= len(matrix) <= 32:
        raise ValueError("Expected 1..32 explicit shards")
    seen_ids, seen_frames, normalized = set(), set(), []
    for row in matrix:
        if not isinstance(row, dict):
            raise ValueError("Each shard must be an object")
        ident = row.get("id", "")
        if not isinstance(ident, str) or not ID_PATTERN.fullmatch(ident) or ident in seen_ids:
            raise ValueError("Invalid or duplicate shard ID")
        seen_ids.add(ident)
        if "frames" in row:
            if "start" in row or "end_exclusive" in row:
                raise ValueError("Shard must use a list OR a range, never both")
            frames = row["frames"]
            if not isinstance(frames, list) or not frames:
                raise ValueError("Explicit frames must be a nonempty array")
        else:
            start, end = row.get("start"), row.get("end_exclusive")
            if type(start) is not int or type(end) is not int or end <= start:
                raise ValueError("Invalid half-open range")
            frames = list(range(start, end))
        if any(type(f) is not int or not 0 <= f < FRAME_COUNT for f in frames):
            raise ValueError("Frame outside source F0000..F1106")
        if sorted(set(frames)) != frames:
            raise ValueError("Each frame list must be unique and sorted")
        if seen_frames.intersection(frames):
            raise ValueError("Duplicate output frame across shards")
        seen_frames.update(frames)
        normalized.append({"id": ident, "frames": frames, "range": "frames" not in row})
    if stage == "stills" and len(seen_frames) > 24:
        raise ValueError("Small still gate must stay at or below 24 frames")
    if stage in {"preview", "final"} and seen_frames != set(range(FRAME_COUNT)):
        raise ValueError("Full preview/final must cover exactly [0,1107)")
    if stage == "final" and (width, height) != (1080, 1920):
        raise ValueError("Final raster must be native 1080x1920")
    if cfg.get("episode_id") != "EP01_DISCIPLINE_MOTIVATION":
        raise ValueError("Wrong current episode")
    if cfg.get("task_scope") != "full_production":
        raise ValueError("Current task authorization missing")
    if cfg.get("runner_profile") != "standard_public_cpu":
        raise ValueError("Unauthorized runner profile")
    if stage == "final":
        if cfg.get("allow_full") is not True:
            raise ValueError("Final request not authorized by scope and gates")
        qa_path = path.parent / "QA.json"
        qa = json.loads(qa_path.read_text())
        if qa.get("reviewed_revision") != cfg.get("episode_revision"):
            raise ValueError("Reviews belong to another revision")
        if any(qa.get("gates", {}).get(g) != "PASS" for g in ["G1_stills", "G2_motion_proofs", "G3_full_preview"]):
            raise ValueError("Required audiovisual review gates not passed")
        if any(i.get("status") != "RESOLVED" and i.get("severity_BLOCKER_MAJOR_MINOR") in {"BLOCKER", "MAJOR"} for i in qa.get("open_issues", [])):
            raise ValueError("Known serious issues must be resolved before final")
    elif cfg.get("allow_full") is not False:
        raise ValueError("Non-final requests must explicitly keep allow_full false")
    render_settings = {k: v for k, v in cfg.items() if k not in EXECUTION_KEYS}
    return {
        "config": cfg,
        "raw_sha256": digest_bytes(raw),
        "render_settings_sha256": json_digest(render_settings),
        "shards": normalized,
        "frames": sorted(seen_frames),
    }

def source_manifest(project_dir, exclude_path=None):
    project_dir = Path(project_dir)
    excluded = Path(exclude_path).resolve() if exclude_path else None
    paths = sorted(p for p in project_dir.rglob("*") if p.is_file()
                   and p.suffix in {".py", ".json", ".ttf", ".otf", ".blend", ".svg", ".png", ".jpg", ".webp"}
                   and "__pycache__" not in p.parts
                   and p.resolve() != excluded)
    files = [{"path": p.relative_to(project_dir).as_posix(),
              "sha256": digest_bytes(p.read_bytes())} for p in paths]
    return {"sha256": json_digest(files), "files": files}

