"""Input and identity helpers for the current R01 proof workload."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]
AUTHOR_PIN = "709befbdfc002d8065014fffa1e86fe174f5b930"
PROOFS = ("opening", "baker", "climax")


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def canonical_digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def project_path(value):
    path = (ROOT / value).resolve()
    if not path.is_relative_to(ROOT.resolve()):
        raise ValueError(f"R01 input path leaves the project: {value}")
    return path


def selected_frames(job, length):
    if job.get("frame_list") is not None:
        if "start" in job or "end" in job:
            raise ValueError(f"Use frame_list or start/end, not both: {job['id']}")
        frames = [int(frame) for frame in job["frame_list"]]
    else:
        frames = list(range(int(job["start"]), int(job["end"]) + 1))
    if not frames or len(frames) != len(set(frames)) or min(frames) < 1 or max(frames) > length:
        raise ValueError(f"Invalid frame coverage in {job['id']}: bake has {length} frames")
    if frames != sorted(frames):
        raise ValueError(f"Frame scope must be ordered: {job['id']}")
    return frames


def load_config(path=None):
    path = Path(path) if path else ROOT / "production/run_config.json"
    config = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(config.get("task_id"), str) or not config["task_id"].strip():
        raise ValueError("An explicit task_id is required")
    if config.get("fps") != 30:
        raise ValueError("The current R01 proofs are baked at 30 fps")
    width, height = (int(value) for value in config["resolution"].split("x"))
    if min(width, height, int(config.get("samples", 16))) < 1:
        raise ValueError("Resolution and samples must be positive")
    jobs = config.get("jobs") or []
    if not jobs or len({job["id"] for job in jobs}) != len(jobs):
        raise ValueError("Job IDs must be present and unique")
    bakes = {}
    coverage = {}
    for job in jobs:
        if job["proof"] not in PROOFS:
            raise ValueError(f"Unknown R01 proof: {job['proof']}")
        if not all(char.isalnum() or char in "_-" for char in job["id"]):
            raise ValueError("Job IDs may contain letters, digits, underscore and hyphen")
        bake_path = project_path(job["bake"])
        expected = job.get("bake_sha256")
        actual = digest(bake_path)
        if not expected or actual != expected:
            raise ValueError(f"Bake hash mismatch or missing in {job['id']}: {actual}")
        if job["bake"] not in bakes:
            bakes[job["bake"]] = json.loads(bake_path.read_text(encoding="utf-8"))
        bake = bakes[job["bake"]]
        if bake["fps"] != config["fps"]:
            raise ValueError(f"Bake FPS mismatch: {job['id']}")
        proof_in_bake = bake.get("r01", {}).get("proof")
        if proof_in_bake and proof_in_bake != job["proof"]:
            raise ValueError(f"Wrong proof bake: {job['id']}")
        frames = selected_frames(job, len(bake["frames"]))
        group = coverage.setdefault(job["proof"], {"frames": [], "bake": job["bake"], "length": len(bake["frames"])})
        if group["bake"] != job["bake"]:
            raise ValueError(f"One proof cannot mix separate bake files: {job['proof']}")
        group["frames"].extend(frames)
    for proof, group in coverage.items():
        frames = group["frames"]
        if len(frames) != len(set(frames)):
            raise ValueError(f"Overlapping jobs in {proof}")
        if config.get("assemble", False) and sorted(frames) != list(range(1, group["length"] + 1)):
            raise ValueError(f"Assembled proof {proof} must cover its whole bake exactly once")
    if config.get("assemble", False) and any(job.get("frame_list") is not None for job in jobs):
        raise ValueError("Still-frame jobs are not video shards; set assemble=false")
    return config, bakes


def verify_author(author_root):
    author_root = Path(author_root).resolve()
    lock_path = ROOT / "production/author_source_lock.json"
    lock = json.loads(lock_path.read_text(encoding="utf-8"))
    if lock["author_pin"] != AUTHOR_PIN:
        raise ValueError("Unexpected author source pin")
    for relative, expected in lock["files"].items():
        if digest(author_root / relative) != expected:
            raise ValueError(f"Author code does not match recovered source: {relative}")
    actual_pin = None
    if (author_root / ".git").exists():
        actual_pin = subprocess.check_output(["git", "-C", str(author_root), "rev-parse", "HEAD"], text=True).strip()
        if actual_pin != AUTHOR_PIN:
            raise ValueError(f"Author checkout is at {actual_pin}, expected {AUTHOR_PIN}")
    return {"pin": AUTHOR_PIN, "git_head": actual_pin,
            "verification": "git_and_code_hashes" if actual_pin else "recovered_code_hashes",
            "code_files_verified": len(lock["files"]), "lock_sha256": digest(lock_path)}


def render_identity(config, job, author_receipt):
    inputs = {}
    for folder in ("scene", "assets", "graphics"):
        path = ROOT / folder
        if not path.exists():
            continue
        for file in sorted(path.rglob("*")):
            if file.is_file() and "__pycache__" not in file.parts:
                inputs[str(file.relative_to(ROOT))] = digest(file)
    # These are existing EP01 asset bytes reused by the R01 breakfast set.
    # Include their real hashes, rather than only hashing files under R01.
    reused_root = ROOT.parent / "ep01_gravity/assets"
    registry = json.loads((reused_root / "acquisition_registry.json").read_text(encoding="utf-8"))
    for role in ("chair", "table", "cup"):
        asset = registry["assets"][role]
        file = reused_root / asset["file"]
        actual = digest(file)
        if actual != asset["sha256"]:
            raise ValueError(f"Reused source asset mismatch: {file}")
        inputs["../ep01_gravity/assets/" + asset["file"]] = actual
    settings = {key: job.get(key, config.get(key, default)) for key, default in
                (("resolution", "540x960"), ("samples", 16), ("quality", "preview"), ("dof", 0), ("blur", 0))}
    identity = {"task_id": config["task_id"], "proof": job["proof"], "fps": config["fps"],
                "author_pin": author_receipt["pin"], "author_code_lock": author_receipt["lock_sha256"],
                "bake_sha256": job["bake_sha256"], "render_inputs": inputs, "settings": settings}
    return canonical_digest(identity), identity, settings
