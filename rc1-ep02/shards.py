"""Divide the chosen timeline into contiguous, independently rendered ranges."""
import hashlib
import json
from pathlib import Path
import argparse

# One original frame per risk cue. All shots retain their full bake and locked city.
SMOKE_FRAMES = {
    "B01": (1, 73, 209),
    "B02": (110,),
    "B03": (123,),
    "B06": (90,),
    "B08": (121,),
    "B09": (124,),
    "B10": (160,),
    "B11": (210,),
}

root = Path(__file__).resolve().parent
parser = argparse.ArgumentParser()
parser.add_argument("mode", choices=("smoke", "preview", "final", "patch"))
parser.add_argument("--reuse", action="store_true", help="Use verified matching recovery inputs")
args = parser.parse_args()
mode = args.mode
if args.reuse and mode == "smoke":
    parser.error("Smoke always uses the requested bake frames directly")
segments = json.loads((root / "timeline.json").read_text())
assert sum(beat["frames"] for beat in segments) == 2536
if mode == "patch":
    request = json.loads((root / "render-request.json").read_text())
    ranges = request["ranges"]
    by_id = {beat["id"]: beat for beat in segments}
    previous_end = {}
    include = []
    for item in sorted(ranges, key=lambda value: (value["beat"], value["first"])):
        beat, first, last = item["beat"], item["first"], item["last"]
        assert previous_end.get(beat, 0) < first <= last <= by_id[beat]["frames"], item
        previous_end[beat] = last
        include.append({"beat": beat, "first": first, "last": last, "name": f"{beat}-{first:04d}"})
    assert include, "Patch requires at least one frame range"
    for beat in previous_end:
        raw = (root / "bakes" / (beat + ".json")).read_bytes()
        assert hashlib.sha256(raw).hexdigest() == by_id[beat]["sha256"], beat
        bake = json.loads(raw)
        assert bake["fps"] == 24 and len(bake["frames"]) == by_id[beat]["frames"], beat
    print(json.dumps({"include": include}, separators=(",", ":")))
    raise SystemExit(0)

reuse_preview = args.reuse and mode == "preview" and (root / "preview-base-run").is_file()
shards = []
for beat in (segments[:2] if mode == "preview" else segments):
    if mode == "smoke" and beat["id"] not in SMOKE_FRAMES:
        continue
    raw = (root / "bakes" / (beat["id"] + ".json")).read_bytes()
    assert hashlib.sha256(raw).hexdigest() == beat["sha256"]
    bake = json.loads(raw)
    assert bake["fps"] == 24 and len(bake["frames"]) == beat["frames"]
    if reuse_preview and beat["id"] != "B01":
        continue
    size = {"smoke": 1, "preview": 16 if reuse_preview else 36, "final": 48}[mode]
    starts = SMOKE_FRAMES[beat["id"]] if mode == "smoke" else range(1, beat["frames"] + 1, size)
    for first in starts:
        assert 1 <= first <= beat["frames"], (beat["id"], first)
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
if args.reuse and mode == "final":
    assert final_recovery.is_file(), "Missing final recovery plan"
    missing = set(json.loads(final_recovery.read_text())["shards"])
    shards = [shard for shard in shards if shard["name"] in missing]
    assert {shard["name"] for shard in shards} == missing
print(json.dumps({"include": shards}, separators=(",", ":")))
