#!/usr/bin/env bash
set -euo pipefail
packages=(xvfb xauth libgl1 libgl1-mesa-dri libegl1 libxi6 libxrender1 libxfixes3 libxkbcommon0 libsm6 libice6 libxxf86vm1 ffmpeg fonts-dejavu-core)
missing=()
for p in "${packages[@]}"; do dpkg-query -W -f='${db:Status-Status}' "$p" 2>/dev/null | grep -qx installed || missing+=("$p"); done
if (( ${#missing[@]} )); then
 sudo apt-get -o Acquire::Retries=2 update -qq
 sudo apt-get install -y --no-install-recommends "${missing[@]}"
fi
cache="$HOME/.cache/bo-blender-5.0.1"; mkdir -p "$cache"
archive=blender-5.0.1-linux-x64.tar.xz; checksum=blender-5.0.1.sha256
fetch(){
 local f="$1" base
 for base in https://mirror.blender.org/release/Blender5.0 https://download.blender.org/release/Blender5.0; do
  if curl -fsSL --connect-timeout 20 --retry 1 --retry-all-errors "$base/$f" -o "$cache/$f.part"; then mv "$cache/$f.part" "$cache/$f"; return; fi
 done
 return 1
}
[[ -s "$cache/$checksum" ]] || fetch "$checksum"
verify(){ (cd "$cache" && grep " $archive\$" "$checksum" | sha256sum -c -); }
if ! verify; then fetch "$archive"; verify; fi
tar -xf "$cache/$archive" -C "$RUNNER_TEMP"
echo "$RUNNER_TEMP/blender-5.0.1-linux-x64" >> "$GITHUB_PATH"
