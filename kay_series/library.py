"""Kay production library. One immutable, self-contained review per delivery."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
STORE = HERE / "records"
STAGES = ("brief", "reuse", "animation", "qa", "delivery", "archive")
REVIEWS = ("visual", "motion", "integration")
USES = ("reuse", "adapt", "reference")
ID = re.compile(r"EP[0-9]{2,}-[a-z0-9_]+-v[1-9][0-9]*")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def fields(data, keys):
    require(isinstance(data, dict), "Expected an object")
    for key in keys:
        require(isinstance(data.get(key), str) and data[key].strip(), f"Missing {key}")


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def evidence(record, deep=False):
    source = record["evidence"]
    fields(source, ["commit", "run", "sha256"])
    require(re.fullmatch("[0-9a-f]{40}", source["commit"]) and source["run"].isdigit(), "Invalid source")
    require(re.fullmatch("[0-9a-f]{64}", source["sha256"]), "Invalid hash")
    if record["kind"] == "baseline":
        require(record["id"] == "EP01-kay_v5-v1" and source["run"] == "48963333215"
                and source["sha256"] == "0d0722b65018e576857e01dd89df17b828f9693128956ed72c9f1725fc007096"
                and source["commit"] == "6d008807fc4de4b1bc48672c05f0726e315e67a4"
                and source["artifact"] == "16611834728", "Unrecognized baseline")
        return
    fields(source, ["manifest"])
    path = (ROOT / source["manifest"]).resolve()
    require(path.is_relative_to(ROOT / "kay_rig/checkpoints") and path.name == "manifest.json",
            "Use a local Kay checkpoint manifest")
    require(digest(path) == source["sha256"], f"Changed manifest: {path}")
    data = json.loads(path.read_text())
    require(str(data["run"]) == source["run"] and data["commit"] == source["commit"], "Run mismatch")
    video = data["video"]
    require((video["width"], video["height"], video["r_frame_rate"]) == (1080, 1920, "60/1")
            and int(video["nb_frames"]) == video["verified_frames"] > 0, "Incomplete media checks")
    for suffix in (".blend", ".mp4", ".png", "rig-qa.json"):
        require(any(key.endswith(suffix) for key in data["files"]), f"Missing {suffix}")
    require((path.parent / "CHECKPOINT.md").is_file(), "Missing checkpoint")
    for name, entry in data["files"].items():
        file = (path.parent / name).resolve()
        require(file.parent == path.parent and file.is_file() and file.stat().st_size == entry["bytes"],
                f"Missing or invalid evidence: {name}")
        if deep:
            require(digest(file) == entry["sha256"], f"Hash mismatch: {name}")


def validate(record, deep=False):
    fields(record, ["id", "kind", "title", "limit", "next"])
    require(ID.fullmatch(record["id"]), "Expected an ID like EP01-name-v1")
    require(record["kind"] in ("episode", "study", "baseline"), "Unknown delivery type")
    fields(record["stages"], STAGES)
    fields(record["qa"], REVIEWS)
    if record["kind"] == "episode":
        fields(record, ["approval"])
        require(record["qa"].get("reviewed") is True, "Full episode needs a recorded QA review")
    for key in ("assets", "lessons"):
        require(isinstance(record[key], list) and record[key], f"Missing {key}")
    for asset in record["assets"]:
        fields(asset, ["name", "use", "how"])
        require(asset["use"] in USES, "Unknown reuse level")
    for lesson in record["lessons"]:
        fields(lesson, ["issue", "rule", "scope"])
    evidence(record, deep)


def records(deep=False):
    for path in sorted(STORE.glob("*.json")):
        data = json.loads(path.read_text())
        validate(data, deep)
        require(path.stem == data["id"], f"Wrong record name: {path}")
        yield data


def publish(data):
    validate(data, True)
    STORE.mkdir(exist_ok=True, parents=True)
    dest = STORE / (data["id"] + ".json")
    with tempfile.NamedTemporaryFile(dir=STORE, mode="w", delete=False) as tmp:
        tmp_path = Path(tmp.name)
        json.dump(data, tmp, ensure_ascii=False, indent=2)
        tmp.write("\n")
    try:
        os.link(tmp_path, dest)
    except FileExistsError:
        require(json.loads(dest.read_text()) == data, "Already archived. Increment version to revise.")
    finally:
        tmp_path.unlink(missing_ok=True)
    print(f"Archived {dest.name}")


def lookup(items, term):
    query = term.casefold()
    for item in items:
        lines = [f"{a['use']} | {a['name']} → {a['how']}" for a in item["assets"]]
        lines.extend(f"{x['scope']} | {x['issue']} → {x['rule']}" for x in item["lessons"])
        if query and query not in item["id"].casefold():
            lines = [line for line in lines if query in line.casefold()]
        if lines:
            print(item["id"], item["title"], "·", item["evidence"].get("manifest", "V5"))
            for line in lines:
                print(" ", line)
            print(" Giới hạn ·", item["limit"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("check")
    commands.add_parser("find").add_argument("term", nargs="?", default="")
    commands.add_parser("close").add_argument("review", type=Path)
    commands.add_parser("template").add_argument("manifest", type=Path, nargs="?")
    args = parser.parse_args()
    if args.command == "close":
        publish(json.loads(args.review.read_text()))
    elif args.command == "check":
        items = list(records(True))
        require(items, "Empty library")
        print(f"{len(items)} records | local hashes verified | baseline pinned by receipt")
    elif args.command == "find":
        lookup(records(), args.term)
    else:
        empty = {
            "id": "", "kind": "episode", "title": "", "stages": dict.fromkeys(STAGES, ""),
            "qa": {**dict.fromkeys(REVIEWS, ""), "reviewed": False}, "approval": "",
            "evidence": {"manifest": "", "sha256": "", "commit": "", "run": ""},
            "assets": [{"name": "", "use": "adapt", "how": ""}],
            "lessons": [{"issue": "", "rule": "", "scope": ""}], "limit": "", "next": "",
        }
        if args.manifest:
            path = args.manifest.resolve()
            manifest = json.loads(path.read_text())
            empty["evidence"] = dict(manifest=str(path.relative_to(ROOT)), sha256=digest(path),
                                     commit=manifest["commit"], run=str(manifest["run"]))
        print(json.dumps(empty, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, KeyError, TypeError) as exc:
        raise SystemExit(f"Kay library: {exc}") from exc
