#!/usr/bin/env bash
# Exercise the exact already verified runtime portion, without city or media.
set -euo pipefail
[[ "$GITHUB_REF_NAME" == render-control-v10 ]]
[[ "$(git hash-object rc1-ep02/setup.sh)" == 04515da6ef97bf946157c54aa05ee8c114f4c4d3 ]]
[[ "$RC_CACHE_PHASE" == seed || "$RC_CACHE_PHASE" == restore ]]
cache="$HOME/.cache/bo-blender-5.0.1"
archive="$cache/blender-5.0.1-linux-x64.tar.xz"
expected=8019580ee1b7262e505f4196a00237ccf743c88d205b38d34201510676e60b09
if [[ "$RC_CACHE_PHASE" == seed ]]; then
  [[ "$RC_CACHE_HIT" != true && ! -e "$archive" ]]
else
  [[ "$RC_CACHE_HIT" == true && -s "$archive" ]]
  printf '%s  %s\n' "$expected" "$archive" | sha256sum -c -
fi
# Run the existing runtime implementation byte-for-byte from its cache boundary.
python3 - <<'PY'
from pathlib import Path
import os
src=Path("rc1-ep02/setup.sh").read_text()
mark='cache="$HOME/.cache/bo-blender-5.0.1"\n'
assert src.count(mark)==1
Path(os.environ["RUNNER_TEMP"],"v10-runtime-only.sh").write_text("#!/usr/bin/env bash\nset -euo pipefail\n"+mark+src.split(mark,1)[1])
PY
start="$(date +%s%N)"
bash "$RUNNER_TEMP/v10-runtime-only.sh" | tee "$RUNNER_TEMP/v10-runtime.log"
runtime_end="$(date +%s%N)"
# No scene, no render. Confirm the extracted executable actually starts.
"$RUNNER_TEMP/blender-5.0.1-linux-x64/blender" --version > "$RUNNER_TEMP/v10-blender-version.txt"
grep -q '^Blender 5\.0\.1' "$RUNNER_TEMP/v10-blender-version.txt"
head -n 2 "$RUNNER_TEMP/v10-blender-version.txt"
printf '%s  %s\n' "$expected" "$archive" | sha256sum -c -
if [[ "$RC_CACHE_PHASE" == restore ]]; then
  grep -qx 'BLENDER_SOURCE=cache' "$RUNNER_TEMP/v10-runtime.log"
  ! grep -q '^BLENDER_TRY=' "$RUNNER_TEMP/v10-runtime.log"
fi
python3 - "$start" "$runtime_end" <<'PY'
import json, os, sys, time
from pathlib import Path
p=Path(os.environ["RUNNER_TEMP"])
r={"phase":os.environ["RC_CACHE_PHASE"],"run_id":int(os.environ["GITHUB_RUN_ID"]),
   "run_attempt":int(os.environ["GITHUB_RUN_ATTEMPT"]),"cache_hit":os.environ["RC_CACHE_HIT"]=="true",
   "archive_bytes":(Path.home()/".cache/bo-blender-5.0.1/blender-5.0.1-linux-x64.tar.xz").stat().st_size,
   "restore_seconds":(int((p/"v10-restore-end").read_text())-int((p/"v10-restore-start").read_text()))/1e9,
   "runtime_seconds":(int(sys.argv[2])-int(sys.argv[1]))/1e9,
   "version_check_and_checksum_seconds":(time.time_ns()-int(sys.argv[2]))/1e9,
   "source":next(x for x in (p/"v10-runtime.log").read_text().splitlines() if x.startswith("BLENDER_SOURCE=")),
   "sha256":"8019580ee1b7262e505f4196a00237ccf743c88d205b38d34201510676e60b09",
   "blender_version":"5.0.1","rendered_video":False}
print("V10_RUNTIME="+json.dumps(r,sort_keys=True))
PY
