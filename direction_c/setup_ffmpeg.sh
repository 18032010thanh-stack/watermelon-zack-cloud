#!/usr/bin/env bash
set -euo pipefail
if command -v ffmpeg >/dev/null && command -v ffprobe >/dev/null; then
  ffmpeg -version | head -n 1
  exit 0
fi
sources=/etc/apt/sources.list.d/ubuntu.sources
[[ -s "$sources" ]] || { echo "Signed Ubuntu sources unavailable"; exit 1; }
opts=(-o "Dir::Etc::sourcelist=$sources" -o "Dir::Etc::sourceparts=-" -o Acquire::Retries=2 -o Acquire::http::Timeout=30)
sudo apt-get "${opts[@]}" update -qq
sudo apt-get "${opts[@]}" install -y --no-install-recommends ffmpeg
command -v ffmpeg
command -v ffprobe
