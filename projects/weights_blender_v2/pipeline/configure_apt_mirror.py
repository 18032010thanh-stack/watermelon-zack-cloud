#!/usr/bin/env python3
"""Use Ubuntu's primary archive on the ephemeral GitHub render runner.

R04 walk job 150120918113 spent its entire eight-minute setup budget fetching
ffmpeg dependencies from azure.archive.ubuntu.com. Only the mirror route is
changed here; APT sources, pockets, signing keys and signature checks remain.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

PRIMARY = "https://archive.ubuntu.com/ubuntu/"


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()


def configure(apt_root, receipt):
    apt_root, receipt = Path(apt_root), Path(receipt)
    receipt.parent.mkdir(parents=True, exist_ok=True)
    changes = []
    mirror_list = apt_root/"apt-mirrors.txt"
    if mirror_list.is_file():
        before = mirror_list.read_text()
        after = PRIMARY+"\n"
        (receipt.parent/"apt-mirrors-before.txt").write_text(before)
        mirror_list.write_text(after)
        changes.append({"file": str(mirror_list), "before_sha256": digest(before),
                        "after_sha256": digest(after), "kind": "mirror-list-only"})
    else:
        # Compatibility fallback for images with a direct Azure URI. No new
        # repository entry is created and Signed-By is preserved byte-for-byte.
        for file in (apt_root/"sources.list", apt_root/"sources.list.d/ubuntu.sources"):
            if not file.is_file():
                continue
            before = file.read_text()
            after = before.replace("http://azure.archive.ubuntu.com/ubuntu", PRIMARY.rstrip("/"))
            after = after.replace("https://azure.archive.ubuntu.com/ubuntu", PRIMARY.rstrip("/"))
            if after != before:
                file.write_text(after)
                changes.append({"file": str(file), "before_sha256": digest(before),
                                "after_sha256": digest(after), "kind": "exact-azure-uri-replacement"})
    result = {"schema_version": 1, "primary_archive": PRIMARY, "changes": changes,
              "repository_signatures_disabled": False,
              "blender_archive_verification_changed": False,
              "scope": "Ephemeral GitHub runner; no vendored V10 file is changed",
              "observed_failure": "R04 walk job150120918113: Azure APT downloads exceeded8minutes before rendering"}
    receipt.write_text(json.dumps(result, indent=2)+"\n")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apt-root", type=Path, default=Path("/etc/apt"))
    parser.add_argument("--receipt", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(configure(args.apt_root, args.receipt)))


if __name__ == "__main__":
    main()
