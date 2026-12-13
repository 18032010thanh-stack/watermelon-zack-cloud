"""Render only preplanned missing R06 ranges on a single allocated runner."""
import json,os,pathlib,shutil,subprocess
jobs=json.loads(os.environ["RECOVERY_RANGES"])
revision=os.environ["RECOVERY_REVISION"]
assert revision=="R06-985bc8068c97"
for j in jobs:
    s,e=j["start"],j["end"]
    assert 0<=s<e<=1800 and j["key"]==f"{s:06d}_{e-1:06d}"
    # Remove only this job's temporary image/cache directories. Preserve encoded shards.
    for directory in (pathlib.Path("preview"),pathlib.Path(os.environ["RUNNER_TEMP"])/"direction_c"):
        if directory.exists():shutil.rmtree(directory)
    subprocess.run([".cenv/bin/python","direction_c/production.py","--frames",",".join(map(str,range(s,e))),"--width","1440","--out","preview","--tol","1"],check=True)
    subprocess.run(["python3","direction_c/encode_shard.py","--start",str(s),"--end",str(e),"--revision",revision,"--src","preview","--out","publish/"+j["key"]],check=True)
    print("RECOVERY_RANGE_VERIFIED",s,e,flush=True)
