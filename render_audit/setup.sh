#!/usr/bin/env bash
set -euo pipefail
mkdir -p source
# Same immutable artifacts and hashes as B09 baseline.
fetch() { gh api "repos/$GITHUB_REPOSITORY/actions/artifacts/$1/zip" > "$2"; }
fetch 15994659468 source/working.zip
echo '5e2ae8ad59d1ef7560e064e398b361d84495f201235e14299304801e581271eb  source/working.zip' | sha256sum -c -
unzip -jo source/working.zip MODERN_CITY_OPTIMIZED_WORKING.blend -d source
fetch 16159502854 source/reference.zip
unzip -p source/reference.zip sample_bake.json > source/b09-sample-bake.json
fetch 16162220300 source/camera.zip
unzip -p source/camera.zip CAMERA_PATH.json > source/b09-camera-path.json
sha256sum -c <<'HASH'
343f04b51ff2d01c46dc9eab9b1773e885ac18041074a64ebf563d5bbeff95f9  source/MODERN_CITY_OPTIMIZED_WORKING.blend
b91e27e74dcd7a9ed8923f4d62aec34a40e06967da7258d3809c9b8a929e8fa5  source/b09-sample-bake.json
351618c991ee59fc2b0bef213cc681a9145ad5b584a4f3160a4ae92479c12ba4  source/b09-camera-path.json
HASH
# Match baseline runtime dependencies for initial experiment. Optimize only after parity.
sudo apt-get update -qq
sudo apt-get install -y xvfb xauth libgl1 libgl1-mesa-dri libegl1 libxi6 libxrender1 libxfixes3 libxkbcommon0 libsm6 libice6 libxxf86vm1 python3-numpy ffmpeg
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
# record environment; don't dump long logs to AI
mkdir -p worker-out
{ lscpu; free -m; nproc; cat /sys/fs/cgroup/cpu.max 2>/dev/null || true; cat /sys/fs/cgroup/memory.max 2>/dev/null || true; df -h .; } > worker-out/hardware.txt
