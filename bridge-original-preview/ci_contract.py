#!/usr/bin/env python3
"""Small adapter for four approved still previews; V10 core is unchanged."""
import hashlib
import json
import os
from pathlib import Path
import re

TASK_ID = "bridge-original-preview-20261211"
REPOSITORY = "18032010thanh-stack/watermelon-zack-cloud"
BRANCH_REF = "refs/heads/bridge-original-preview-20261211"
SCENES = [0, 1, 2, 3]
ID_PATTERN = re.compile(r"[a-z0-9][a-z0-9_-]{0,63}")
EXPECTED_FIELDS = {
    "schema_version", "task_id", "request_id", "stage", "allow_full", "output_kind",
    "scene_ids", "width", "height", "samples", "seed", "max_parallel", "blender_version",
}


def digest_bytes(raw):
    return hashlib.sha256(raw).hexdigest()


def json_digest(value):
    return digest_bytes(json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode())


def validate_config(cfg):
    if type(cfg) is not dict or set(cfg) != EXPECTED_FIELDS:
        raise ValueError("Only the explicit still-preview request fields are allowed; no frame ranges or full-film inputs")
    if cfg["schema_version"] != 1 or cfg["task_id"] != TASK_ID:
        raise ValueError("Wrong schema/current task")
    if type(cfg["request_id"]) is not str or not ID_PATTERN.fullmatch(cfg["request_id"]):
        raise ValueError("Invalid request_id")
    if cfg["stage"] != "preview_stills" or cfg["output_kind"] != "images" or cfg["allow_full"] is not False:
        raise ValueError("Only still previews are authorized; full-film rendering is disabled")
    if (type(cfg["scene_ids"]) is not list or any(type(x) is not int for x in cfg["scene_ids"])
            or cfg["scene_ids"] != SCENES):
        raise ValueError("Exactly the four ordered scene IDs [0,1,2,3] are authorized")
    expected = {"width": 1080, "height": 1920, "samples": 32, "seed": 20261211, "max_parallel": 4}
    for key, value in expected.items():
        if type(cfg[key]) is not int or cfg[key] != value:
            raise ValueError(f"{key} is locked to {value} for this preview request")
    if cfg["blender_version"] != "5.0.1":
        raise ValueError("The preview uses the verified V10 Blender 5.0.1 runtime")
    return cfg


def load_request(path):
    path = Path(path)
    raw = path.read_bytes()
    cfg = validate_config(json.loads(raw))
    settings = {k: v for k, v in cfg.items() if k not in {"request_id", "max_parallel"}}
    return {"config": cfg, "raw_sha256": digest_bytes(raw), "render_settings_sha256": json_digest(settings)}


def execution_identity():
    if os.environ.get("GITHUB_ACTIONS") != "true":
        raise ValueError("ci_run is for GitHub execution; local diagnostics must call render.py directly")
    if os.environ.get("GITHUB_REPOSITORY") != REPOSITORY or os.environ.get("GITHUB_REF") != BRANCH_REF:
        raise ValueError("Unexpected repository or branch for the still-preview task")
    sha = os.environ.get("GITHUB_SHA", "")
    run = os.environ.get("GITHUB_RUN_ID", "")
    attempt = os.environ.get("GITHUB_RUN_ATTEMPT", "")
    if not re.fullmatch(r"[0-9a-f]{40}", sha) or not run.isdigit() or int(run) < 1 or not attempt.isdigit() or int(attempt) < 1:
        raise ValueError("Incomplete immutable GitHub run identity")
    return {"repository": REPOSITORY, "branch_ref": BRANCH_REF, "head_sha": sha,
            "run_id": run, "run_attempt": attempt, "job": os.environ.get("GITHUB_JOB")}


def source_manifest(project_dir, exclude_path=None):
    project_dir = Path(project_dir)
    excluded = Path(exclude_path).resolve() if exclude_path else None
    extensions = {".py", ".json", ".ttf", ".otf", ".blend", ".svg", ".png", ".jpg", ".webp"}
    paths = sorted(p for p in project_dir.rglob("*") if p.is_file() and p.suffix in extensions
                   and "__pycache__" not in p.parts and p.resolve() != excluded)
    files = [{"path": p.relative_to(project_dir).as_posix(), "sha256": digest_bytes(p.read_bytes())} for p in paths]
    return {"sha256": json_digest(files), "files": files}
