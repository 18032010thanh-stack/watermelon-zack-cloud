#!/usr/bin/env bash
# Project wrapper around the byte-locked original V10 runtime setup.
set -euo pipefail
: "${RUNNER_TEMP:?GitHub runner environment required}"
: "${GITHUB_PATH:?GitHub runner environment required}"
weights_task_id="${1:?Explicit render task ID required}"
[[ "$weights_task_id" =~ ^[a-zA-Z0-9_.-]+$ ]]
weights_project_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
weights_output="$weights_project_root/output/$weights_task_id"
mkdir -p "$weights_output"
exec > >(tee "$weights_output/setup.log") 2>&1
echo "WEIGHTS_SETUP_TASK=$weights_task_id"
echo "WEIGHTS_SETUP_MIRROR=https://archive.ubuntu.com/ubuntu/"
python3 "$weights_project_root/pipeline/vendor/render_control_v10/VERIFY_SOURCE.py"
sudo python3 "$weights_project_root/pipeline/configure_apt_mirror.py" \
  --receipt "$weights_output/setup_mirror.json"
# Package names, APT verification, Blender5.0.1 SHA256, cache handling and
# official archive fallback logic remain in the original verified script.
bash "$weights_project_root/pipeline/vendor/render_control_v10/runtime/setup-blender.sh"
echo "WEIGHTS_SETUP_COMPLETE=1"
