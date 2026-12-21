#!/usr/bin/env bash
set -euo pipefail
id=$1
scope=$2
dest=proof/$id
cp rewind/adapter.py r01_newspaper/scene/adapter.py
mkdir -p "$dest"
python rewind/bake.py generated "$id"
if test -f rewind/bake_lock.json; then python rewind/control.py verify "$id"; fi
# Load project callbacks in memory, preserving both source trees.
python - <<'PY'
from pathlib import Path
import os
r=Path('r01_newspaper/scene/render_r01.py')
s=r.read_text().replace('SET_MODULE_NAME = "full_sets"','SET_MODULE_NAME = "adapter"')
assert s!=r.read_text()
Path('launch.py').write_text('import sys;sys.path.insert(0,'+repr(str(Path("rewind").resolve()))+');__file__='+repr(str(r.resolve()))+'\nexec(compile('+repr(s)+',__file__,"exec"))')
PY
xvfb-run -a blender -b --factory-startup -t 4 --python-exit-code 1 -P launch.py -- --author-root "$PWD/author" --proof story --bake "$PWD/generated/$id.json" --outdir "$PWD/$dest" --res 1080x1920 --quality final --samples 24 --render-profile shadow_budget_1_6 --frame-list "$scope"
