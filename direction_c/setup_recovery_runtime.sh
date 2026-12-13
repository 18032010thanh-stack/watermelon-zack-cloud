#!/usr/bin/env bash
# Alternate standard Linux runner preparation; keep the locked R06 runtime script unchanged.
set -euo pipefail
if [[ -r /etc/apt/sources.list.d/ubuntu.sources ]]; then
  sources=/etc/apt/sources.list.d/ubuntu.sources
elif [[ -r /etc/apt/sources.list ]]; then
  sources=/etc/apt/sources.list
else
  echo "No official Ubuntu apt source file" >&2; exit 1
fi
packages=(fonts-dejavu-core xvfb xauth libgl1 libgl1-mesa-dri libegl1 libxi6 libxrender1 libxfixes3 libxkbcommon0 libsm6 libice6 libxxf86vm1 ffmpeg python3-venv g++ zlib1g-dev)
missing=()
for package in "${packages[@]}"; do
  if ! dpkg-query -W -f='${db:Status-Status}' "$package" 2>/dev/null | grep -qx installed; then
    missing+=("$package")
  fi
done
if (( ${#missing[@]} )); then
  opts=(-o "Dir::Etc::sourcelist=$sources" -o "Dir::Etc::sourceparts=-" -o Acquire::Retries=2 -o Acquire::http::Timeout=30)
  sudo apt-get "${opts[@]}" update -qq
  sudo apt-get "${opts[@]}" install -y --no-install-recommends "${missing[@]}"
fi
export RC1_BLENDER_ARTIFACT_ID=0
bash direction_c/setup-blender.sh
python3 -m venv --system-site-packages .cenv
.cenv/bin/python -c 'import numpy, PIL' || .cenv/bin/pip -q install numpy==2.2.6 Pillow==11.3.0
