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
print(json.dumps({"include": shards}, separators=(",", ":")))
