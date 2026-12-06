#!/usr/bin/env bash
# Working-only installer. Hash obtained from actual successful baseline 47607823543.
set -euo pipefail
sha=84098912789dc450e95697c4184fb8a90acbe5111c2ba4aede3fecb57806a168
archive="$HOME/.cache/zack-blender/blender-5.2.2-linux-x64.tar.xz"
mkdir -p "$(dirname "$archive")"
valid(){ [ -s "$archive" ] && printf '%s  %s\n' "$sha" "$archive" | sha256sum -c -; }
if ! valid; then
  rm -f "$archive"
  name=blender-5.2.2-linux-x64.tar.xz
  for root in https://download.blender.org https://mirror.blender.org https://mirrors.ocf.berkeley.edu/blender https://ftp.halifax.rwth-aachen.de/blender; do
    echo "Trying authorized Blender mirror: $root"
    rm -f "$archive.part"
    if wget --no-verbose --timeout=40 --tries=1 -O "$archive.part" "$root/release/Blender5.2/$name" && printf '%s  %s\n' "$sha" "$archive.part" | sha256sum -c -; then
      mv "$archive.part" "$archive"
      break
    fi
    rm -f "$archive.part"
  done
fi
valid || { echo 'BLOCKED: no archive matched known-good SHA256'; exit 1; }
mkdir -p /tmp/blender
tar -xJf "$archive" -C /tmp/blender --strip-components=1
/tmp/blender/blender --version | grep 'Blender 5.2.2'
