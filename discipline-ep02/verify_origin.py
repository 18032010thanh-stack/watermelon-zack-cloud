"""Verify original files against their approved Git blob SHA, not another branch."""
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parent
EXPECTED={"motion.py":"8cdaf6b87909777c206d7a7e5da18e660d44ff56","stage.py":"a386005791816fc1fd3084e30d100d0665df059e","canvas.py":"42f26f92a86ef86cc4f6acaa7bb82b7db8767527","props.py":"d24f402790a49582262a20ff32e724a9dcd570d6","ci_plan.py":"f82d15155a3090ea04590253a47c47b0c3abce33","ci_run.py":"08faf7c878aec341d9876ff49bc078ce7267ac48"}
for name,sha in EXPECTED.items():
    raw=(ROOT/name).read_bytes()
    got=hashlib.sha1(('blob %d\0'%len(raw)).encode()+raw).hexdigest()
    assert got==sha,(name,got,sha)
print(json.dumps({'approved_commit':'ec43a851996c767e95bfb10e3df790c719d95275','exact_blobs':EXPECTED,'status':'PASS'},indent=2))
