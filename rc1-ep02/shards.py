"""Divide the chosen timeline into contiguous, independently rendered ranges."""
import hashlib
import json
from pathlib import Path
import sys

root = Path(__file__).resolve().parent
mode = sys.argv[1]
assert mode in {"preview", "final"}, mode
segments = json.loads((root / "timeline.json").read_text())
assert sum(beat["frames"] for beat in segments) == 2536
reuse_preview = mode == "preview" and (root / "preview-base-run").is_file()
shards = []
for beat in (segments[:2] if mode == "preview" else segments):
    raw = (root / "bakes" / (beat["id"] + ".json")).read_bytes()
    assert hashlib.sha256(raw).hexdigest() == beat["sha256"]
    bake = json.loads(raw)
    assert bake["fps"] == 24 and len(bake["frames"]) == beat["frames"]
    if reuse_preview and beat["id"] != "B01":
        continue
    size = 16 if reuse_preview else (36 if mode == "preview" else 48)
    for first in range(1, beat["frames"] + 1, size):
        shards.append({
            "beat": beat["id"],
            "first": first,
            "last": min(first + size - 1, beat["frames"]),
            "name": f"{beat['id']}-{first:04d}",
        })
recovery = root / "preview-recovery.json"
if reuse_preview and recovery.is_file():
    first = json.loads(recovery.read_text())["first"]
    shards = [shard for shard in shards if shard["first"] == first]
    assert len(shards) == 1, "Expected exactly one missing preview range"
final_recovery = root / "final-recovery.json"
if mode == "final" and final_recovery.is_file():
    missing = set(json.loads(final_recovery.read_text())["shards"])
    shards = [shard for shard in shards if shard["name"] in missing]
    assert {shard["name"] for shard in shards} == missing
print(json.dumps({"include": shards}, separators=(",", ":")))
