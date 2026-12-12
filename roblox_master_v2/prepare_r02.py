"""Prepare bounded pilot retakes. Original tracked R01 files are never edited."""
import argparse, copy, hashlib, json, shutil, subprocess, sys
from pathlib import Path

ORIGINAL_INTERIOR_SHA="b07c3ff1589bdc73b429fbeb058b05070576869d0664b396d19bdfd20ef587f6"

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,obj):p.write_text(json.dumps(obj,indent=2)+"\n",encoding="utf-8")
def plan(root,request):
    q=json.loads(request.read_text())
    for p,expected in q["source_trees"].items():
        actual=subprocess.check_output(["git","rev-parse","HEAD:"+p],cwd=root,text=True).strip()
        if actual!=expected:raise ValueError("Original tree changed: "+p)
    gen=root/"r01_newspaper/master_v2_generated"
    c=json.loads((gen/"native_config.json").read_text())
    all_jobs={j["id"]:j for j in c["jobs"]}
    if {k:j["bake_sha256"] for k,j in all_jobs.items()}!=q["expected_bakes"]:raise ValueError("Unexpected locally-tested bake bytes")
    n=copy.deepcopy(c);n["task_id"]="master_v2_r02_native";n["jobs"]=[all_jobs[k] for k in q["native"]]
    m=copy.deepcopy(c);m.update(task_id="master_v2_r02_motion",phase="bounded_motion_diagnostic",
        resolution="270x480",samples=6,quality="preview",render_profile="author_final",keep_frames=True,jobs=[])
    for k,(start,end) in q["motion"].items():
        j=copy.deepcopy(all_jobs[k]);j.pop("frame_list");j.update(start=start,end=end);m["jobs"].append(j)
    if sum(len(j["frame_list"]) for j in n["jobs"])>q["native_limit"]:raise ValueError("Native cap exceeded")
    if sum(j["end"]-j["start"]+1 for j in m["jobs"])>q["preview_limit"]:raise ValueError("Preview cap exceeded")
    write(gen/"native_config.json",n);write(gen/"motion_config.json",m)
    sys.path.insert(0,str(root/"r01_newspaper/production"))
    from common import load_config
    for name in ("native","motion"):load_config(gen/(name+"_config.json"))
    matrix=[{"shot":j["id"],"kind":kind,"render_timeout":9 if kind=="native" else 13} for kind,cfg in (("native",n),("motion",m)) for j in cfg["jobs"]]
    print(json.dumps(matrix,separators=(",",":")))
def overlay(root,workspace,receipt):
    workspace.mkdir(parents=True,exist_ok=False)
    shutil.copytree(root/"r01_newspaper",workspace/"r01_newspaper")
    shutil.copytree(root/"ep01_gravity/assets",workspace/"ep01_gravity/assets")
    original=root/"r01_newspaper/scene/full_interior_sets.py"
    p=workspace/"r01_newspaper/scene/full_interior_sets.py"
    if sha(original)!=ORIGINAL_INTERIOR_SHA or sha(p)!=ORIGINAL_INTERIOR_SHA:raise ValueError("Original interior SHA mismatch")
    text=p.read_text()
    old="    handles['corridor_desk']=_school_desk('corridor_isolated_desk',desk_loc)\n    handles['hero_desk']=handles['corridor_desk']"
    new="    # Master V2 dressing overlay: no stray classroom desk in new pilot corridor.\n    if not str(action or '').startswith('master_v2_'):\n        handles['corridor_desk']=_school_desk('corridor_isolated_desk',desk_loc)\n        handles['hero_desk']=handles['corridor_desk']"
    if text.count(old)!=1:raise ValueError("Overlay anchor mismatch")
    p.write_text(text.replace(old,new),encoding="utf-8")
    compile(p.read_text(),str(p),"exec")
    if sha(original)!=ORIGINAL_INTERIOR_SHA:raise ValueError("Original file modified")
    write(receipt,{"scope":"pilot_only_ephemeral_workspace","original_sha256":ORIGINAL_INTERIOR_SHA,"overlay_sha256":sha(p),"original_unchanged":True})
if __name__=="__main__":
    ap=argparse.ArgumentParser();ap.add_argument("mode",choices=["plan","overlay"]);ap.add_argument("--root",type=Path,default=Path.cwd());ap.add_argument("--request",type=Path);ap.add_argument("--workspace",type=Path);ap.add_argument("--receipt",type=Path);a=ap.parse_args()
    if a.mode=="plan":plan(a.root.resolve(),a.request)
    else:overlay(a.root.resolve(),a.workspace,a.receipt)
