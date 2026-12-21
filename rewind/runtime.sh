#!/usr/bin/env bash
# Isolate apt metadata for this run. Don't depend on unrelated runner vendor feeds.
set -euo pipefail
list=/etc/apt/sources.list.d/ubuntu.sources
if [ -s "$list" ]; then
  export APT_CONFIG="$RUNNER_TEMP/rewind-apt"
  printf 'Dir::Etc::sourcelist "%s";\nDir::Etc::sourceparts "-";\n' "$list" > "$APT_CONFIG"
  # Use a staged runtime script since sudo clears APT_CONFIG.
  sed 's/sudo apt-get/sudo env APT_CONFIG="$APT_CONFIG" apt-get/g' ep01_gravity/render_v10/runtime/setup-blender.sh > "$RUNNER_TEMP/rewind-setup.sh"
  bash "$RUNNER_TEMP/rewind-setup.sh"
else
  bash ep01_gravity/render_v10/runtime/setup-blender.sh
fi
