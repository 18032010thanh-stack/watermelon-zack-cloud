"""Compare frozen r04 and repaired EP01 primitive streams; never renders images.

Each package is evaluated in an isolated fresh Python process. Native renderer
settings are held at the actual G2 profile. Equality proves renderer-input scope,
not pixel equality, perceptual quality, audio, or provenance of downloaded PNGs.
"""
from __future__ import annotations
import argparse, concurrent.futures, hashlib, importlib, json, os, re, subprocess, sys
from datetime import datetime, timezone
from pathlib import Path

DEPENDENCIES = ["canvas.py", "stage.py", "base_motion.py", "base_props.py",
                "renderer_base.py", "ep01_contract.py", "ep01_stage.py",
                "ep01_motion.py", "ep01_props.py", "render.py"]
FONT = Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")
PROFILE = {"width":540,"height":960,"fps":30,"samples":16,"seed":411201,
           "render_engine":"BLENDER_CYCLES_CPU","blender_version":"5.0.1",
           "frame_mapping":"blender=source+1","threads":4,
           "font_path":str(FONT)}

def file_hash(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def compact(value):
    return json.dumps(value,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode()

def digest(value):
    return hashlib.sha256(compact(value)).hexdigest()

def source_hashes(root):
    return {f:file_hash(root/f) for f in DEPENDENCIES}

def ranges(values):
    result=[]
    for f in values:
        if result and result[-1][1]==f:result[-1][1]=f+1
        else:result.append([f,f+1])
    return result

def worker(root, dest):
    root=Path(root).resolve();dest=Path(dest).resolve()
    before=source_hashes(root)
    sys.path.insert(0,str(root))
    render=importlib.import_module("render")
    contract=importlib.import_module("ep01_contract")
    profile=dict(PROFILE,font_sha256=file_hash(FONT))
    rows=[]
    for frame in range(contract.FRAME_COUNT):
        row={"frame":frame,"modes":{}}
        for mode in ["beauty","no_fx"]:
            canvas,state=render.assemble_canvas(frame,no_fx=mode=="no_fx")
            avoid=getattr(canvas,"label_avoid_boxes",[])
            camera=canvas.camera
            command_bytes=compact(canvas.commands)
            # This is exactly compact({'camera': camera, 'commands': ...,
            # 'label_avoid_boxes': avoid, 'profile': profile}), with the large
            # command serialization reused instead of generated twice.
            native_bytes=(b'{"camera":'+compact(camera)+b',"commands":'+command_bytes+
                          b',"label_avoid_boxes":'+compact(avoid)+b',"profile":'+compact(profile)+b'}')
            row["modes"][mode]={
                "commands_sha256":hashlib.sha256(command_bytes).hexdigest(),
                "label_avoid_boxes_sha256":digest(avoid),
                "camera_sha256":digest(camera),
                "native_input_sha256":hashlib.sha256(native_bytes).hexdigest(),
                "state_sha256":digest(state),
                "command_count":len(canvas.commands)}
        rows.append(row)
        if frame%200==0:
            print(f"SCOPE_PROGRESS {root.name} {frame}/{contract.FRAME_COUNT}",flush=True)
    after=source_hashes(root)
    assert before==after,"Source changed during scope evaluation"
    result={"package":str(root),"revision":contract.REVISION,"frame_count":contract.FRAME_COUNT,
            "source_hashes":before,"sources_stable_during_evaluation":True,
            "profile":profile,"frames":rows}
    dest.write_text(json.dumps(result,indent=2)+"\n")

def main():
    ap=argparse.ArgumentParser();ap.add_argument("--worker",nargs=2,metavar=("PACKAGE","OUTPUT"))
    ap.add_argument("--old");ap.add_argument("--new");ap.add_argument("--output")
    ap.add_argument("--reuse-old-worker",action="store_true")
    args=ap.parse_args()
    if args.worker:return worker(*args.worker)
    oldroot=Path(args.old).resolve();newroot=Path(args.new).resolve();out=Path(args.output).resolve()
    tmp=out.parent;oldout=tmp/"R05_SCOPE_OLD_COMMAND_HASHES.json";newout=tmp/"R05_SCOPE_NEW_COMMAND_HASHES.json"
    def run(root,dest):
        subprocess.run([sys.executable,str(Path(__file__).resolve()),"--worker",str(root),str(dest)],check=True,cwd=root)
    reuse_old=False
    if args.reuse_old_worker:
        cached=json.loads(oldout.read_text())
        assert cached['package']==str(oldroot) and cached['source_hashes']==source_hashes(oldroot)
        assert cached['frame_count']==1107 and len(cached['frames'])==1107
        assert cached['profile']==dict(PROFILE,font_sha256=file_hash(FONT))
        reuse_old=True
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        a=None if reuse_old else pool.submit(run,oldroot,oldout)
        b=pool.submit(run,newroot,newout)
        if a:a.result()
        b.result()
    old=json.loads(oldout.read_text());new=json.loads(newout.read_text())
    assert old['profile']==new['profile']
    assert old['frame_count']==new['frame_count']==1107
    oldcontract=(oldroot/'ep01_contract.py').read_text();newcontract=(newroot/'ep01_contract.py').read_text()
    normalized=lambda s:re.sub(r"^REVISION\s*=.*$","REVISION = '<metadata>'",s,flags=re.M)
    assert normalized(oldcontract)==normalized(newcontract),'Non-metadata contract change'
    rows=[];changed={m:[] for m in ['beauty','no_fx']};unchanged={m:[] for m in changed}
    for a,b in zip(old['frames'],new['frames']):
        assert a['frame']==b['frame'];f=a['frame'];row={'frame':f,'modes':{}}
        for mode in changed:
            aa=a['modes'][mode];bb=b['modes'][mode]
            same=aa['native_input_sha256']==bb['native_input_sha256']
            (unchanged if same else changed)[mode].append(f)
            row['modes'][mode]={'unchanged_native_input':same,'r04':aa,'repaired':bb}
        row['unchanged_in_both_modes']=all(v['unchanged_native_input'] for v in row['modes'].values())
        rows.append(row)
    combined_changed=sorted(set(changed['beauty'])|set(changed['no_fx']))
    combined_unchanged=[f for f in range(1107) if f not in set(combined_changed)]
    aggs={}
    for mode in changed:
        entries=[{'frame':f,**old['frames'][f]['modes'][mode]} for f in unchanged[mode]]
        newentries=[{'frame':f,**new['frames'][f]['modes'][mode]} for f in unchanged[mode]]
        # State hashes are tracked separately: scope equality uses actual native inputs.
        primitive_old=[{'frame':e['frame'],'commands_sha256':e['commands_sha256']} for e in entries]
        primitive_new=[{'frame':e['frame'],'commands_sha256':e['commands_sha256']} for e in newentries]
        native_old=[{'frame':e['frame'],'native_input_sha256':e['native_input_sha256']} for e in entries]
        native_new=[{'frame':e['frame'],'native_input_sha256':e['native_input_sha256']} for e in newentries]
        assert primitive_old==primitive_new and native_old==native_new
        aggs[mode]={'unchanged_frame_count':len(entries),
                    'r04_unchanged_primitive_hash_manifest_sha256':digest(primitive_old),
                    'repaired_unchanged_primitive_hash_manifest_sha256':digest(primitive_new),
                    'r04_unchanged_native_input_hash_manifest_sha256':digest(native_old),
                    'repaired_unchanged_native_input_hash_manifest_sha256':digest(native_new)}
    dependencies=[{'file':f,'r04_sha256':old['source_hashes'][f],'repaired_sha256':new['source_hashes'][f],
                   'byte_identical':old['source_hashes'][f]==new['source_hashes'][f]} for f in DEPENDENCIES]
    result={
        'schema_version':1,'assessment':'R04_TO_REPAIRED_FULL_EPISODE_PRIMITIVE_SCOPE',
        'created_utc':datetime.now(timezone.utc).isoformat(),'old_head_sha':'51b6b75683fa1501f59279b54744524bbeb52a54',
        'old_revision':old['revision'],'repaired_revision_at_evaluation':new['revision'],
        'frame_count':1107,'comparison_pairs':2214,'mode_count':2,'native_profile':old['profile'],
        'method':'Separate fresh Python workers import each complete package. Evaluate assemble_canvas on every source frame in both beauty and no_fx. Canonical JSON (sorted keys, compact separators, finite numbers) hashes ordered Canvas.commands, label avoidance boxes, camera and identical native profile. Actual scene state hashes retained for diagnostic comparison.',
        'sources_stable_during_evaluation':old['sources_stable_during_evaluation'] and new['sources_stable_during_evaluation'],
        'old_worker_reused_after_rechecking_frozen_source_and_profile':reuse_old,
        'dependencies':dependencies,
        'contract_metadata_exception':{'normalized_contract_byte_equal':True,'old_revision':old['revision'],'new_revision':new['revision'],'only_revision_assignment_allowed':True},
        'changed_frames_by_mode':changed,'changed_ranges_by_mode_end_exclusive':{m:ranges(v) for m,v in changed.items()},
        'changed_frames_union':combined_changed,'changed_ranges_union_end_exclusive':ranges(combined_changed),
        'unchanged_frames_both_modes':combined_unchanged,'unchanged_ranges_both_modes_end_exclusive':ranges(combined_unchanged),
        'unchanged_aggregates':aggs,'frames':rows,
        'worker_receipts':{'old':{'file':str(oldout),'sha256':file_hash(oldout)},'repaired':{'file':str(newout),'sha256':file_hash(newout)}},
        'comparison_script':{'file':str(Path(__file__).resolve()),'sha256':file_hash(Path(__file__))},
        'reuse_policy':{'conditional':True,'conditions':['Original PNGs must pass their original r04 manifest, artifact and frozen-source receipt verification.','Reuse only frames whose actual native inputs are equal in the required mode.','Native renderer, Blender runtime, font bytes, seed, resolution and samples must match the original required profile.','Changed frames require new native rendering and separate visual review.'],
                       'not_claimed':['No pixel-equality claim between unrendered new images and original images.','No playback or audio listening approval.','No G2/G3 gate approval from primitive hashes.']}}
    out.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({'report':str(out),'changed_ranges':result['changed_ranges_union_end_exclusive'],'changed_count':len(combined_changed),'unchanged_count':len(combined_unchanged),'dependencies':dependencies},indent=2))

if __name__=='__main__':main()
