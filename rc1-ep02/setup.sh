#!/usr/bin/env bash
set -euo pipefail
mkdir -p source
# Same immutable artifacts and hashes as B09 baseline.
fetch() {
  local id="$1" destination="$2"
  for attempt in 1 2; do
    if timeout 150s gh api "repos/$GITHUB_REPOSITORY/actions/artifacts/$id/zip" > "$destination.part"; then
      mv "$destination.part" "$destination"
      return
    fi
  done
  echo "Failed to download pinned city artifact $id after two attempts" >&2
  return 1
}
fetch 15994659468 source/working.zip
echo '5e2ae8ad59d1ef7560e064e398b361d84495f201235e14299304801e581271eb  source/working.zip' | sha256sum -c -
unzip -jo source/working.zip MODERN_CITY_OPTIMIZED_WORKING.blend -d source
echo '343f04b51ff2d01c46dc9eab9b1773e885ac18041074a64ebf563d5bbeff95f9  source/MODERN_CITY_OPTIMIZED_WORKING.blend' | sha256sum -c -
packages=(xvfb xauth libgl1 libgl1-mesa-dri libegl1 libxi6 libxrender1 libxfixes3 libxkbcommon0 libsm6 libice6 libxxf86vm1)
missing=()
for package in "${packages[@]}"; do
  if ! dpkg-query -W -f='${db:Status-Status}' "$package" 2>/dev/null | grep -qx installed; then
    missing+=("$package")
  fi
done
if ! command -v ffmpeg >/dev/null || ! command -v ffprobe >/dev/null; then
  missing+=(ffmpeg)
fi
if (( ${#missing[@]} )); then
  sudo apt-get -o Acquire::Retries=2 -o Acquire::http::Timeout=30 update -qq
  sudo apt-get -o Acquire::Retries=2 -o Acquire::http::Timeout=30 install -y --no-install-recommends "${missing[@]}"
fi
cache="$HOME/.cache/bo-blender-5.0.1"
mkdir -p "$cache"
archive=blender-5.0.1-linux-x64.tar.xz
checksum=blender-5.0.1.sha256
fetch_release(){
  local f="$1" base
  for base in https://mirror.blender.org/release/Blender5.0 https://download.blender.org/release/Blender5.0; do
    if curl -fsSL --connect-timeout 20 --retry 1 --retry-all-errors "$base/$f" -o "$cache/$f.part"; then mv "$cache/$f.part" "$cache/$f"; return; fi
    rm -f "$cache/$f.part"
  done
  return 1
}
[[ -s "$cache/$checksum" ]] || fetch_release "$checksum"
verify(){ (cd "$cache" && grep " $archive\$" "$checksum" | sha256sum -c -); }
if ! verify; then rm -f "$cache/$archive"; fetch_release "$archive"; verify; fi
tar -xf "$cache/$archive" -C "$RUNNER_TEMP"
echo "$RUNNER_TEMP/blender-5.0.1-linux-x64" >> "$GITHUB_PATH"
