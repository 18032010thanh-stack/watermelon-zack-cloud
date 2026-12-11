"""Bounded r05->r06 proof for the two authorized visibility-literal edits."""
from __future__ import annotations
import ast, concurrent.futures, hashlib, importlib, json, subprocess, sys, tempfile
from datetime import datetime, timezone
from pathlib import Path

BASE=Path('/workspace/scratch/0d8a68b1972a')
OLD=BASE/'ep01_frozen_r05'
NEW=BASE/'ep01'
QA=NEW/'qa'
DEPS=['canvas.py','stage.py','base_motion.py','base_props.py','renderer_base.py',
      'ep01_contract.py','ep01_stage.py','ep01_motion.py','ep01_props.py','render.py']
FONT=Path('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf')
PROFILE={'width':540,'height':960,'fps':30,'samples':16,'seed':411201,
         'render_engine':'BLENDER_CYCLES_CPU','blender_version':'5.0.1',
         'threads':4,'frame_mapping':'blender=source+1','font_path':str(FONT)}

def canonical(x):
    return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
def digest(x):return hashlib.sha256(canonical(x)).hexdigest()
def file_hash(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def hashes(root):return {name:file_hash(root/name) for name in DEPS}
def ranges(frames):
    out=[]
    for f in sorted(frames):
        if out and out[-1][1]==f:out[-1][1]=f+1
        else:out.append([f,f+1])
    return out

def worker(root,selection,out):
    root=Path(root);frames=json.loads(Path(selection).read_text());before=hashes(root)
    sys.path.insert(0,str(root));render=importlib.import_module('render')
    profile=dict(PROFILE,font_sha256=file_hash(FONT));rows=[]
    for i,f in enumerate(frames):
        entry={'frame':f,'modes':{}}
        for mode in ['beauty','no_fx']:
            c,state=render.assemble_canvas(f,no_fx=mode=='no_fx')
            avoid=c.label_avoid_boxes
            attrs={k:v for k,v in vars(c).items() if k not in ['commands','label_avoid_boxes']}
            cmd_bytes=canonical(c.commands)
            native_bytes=(b'{"canvas_attributes":'+canonical(attrs)+b',"commands":'+cmd_bytes+
                          b',"label_avoid_boxes":'+canonical(avoid)+b',"profile":'+canonical(profile)+b'}')
            entry['modes'][mode]={'commands_sha256':hashlib.sha256(cmd_bytes).hexdigest(),
                'label_avoid_boxes_sha256':digest(avoid),'canvas_attributes_sha256':digest(attrs),
                'native_input_sha256':hashlib.sha256(native_bytes).hexdigest(),
                'state_sha256':digest(state),'command_count':len(c.commands)}
        rows.append(entry)
        if i%30==0:print('BOUNDED_SCOPE_PROGRESS',root.name,i,len(frames),flush=True)
    assert hashes(root)==before,'Source changed during worker'
    result={'source_hashes':before,'profile':profile,'frames':rows,'sources_stable':True}
    Path(out).write_text(json.dumps(result,indent=2)+'\n')

def main():
    old_hashes,new_hashes=hashes(OLD),hashes(NEW)
    frozen=json.loads((OLD/'FROZEN_SOURCE.json').read_text())
    assert frozen['head_sha']=='6d41c2da624a76dee710dff9dd92cf18d8e6b01c'
    assert frozen['run_id']==48827700580 and frozen['render_dependencies']==old_hashes
    assert new_hashes['ep01_motion.py']=='2c93d83c584557dc21276e7f95fc9eaa8d85064a045b7bb9936354946df9fafe'
    old_motion=(OLD/'ep01_motion.py').read_bytes();new_motion=(NEW/'ep01_motion.py').read_bytes()
    edits=[(b"'visible':540<=f<783",b"'visible':540<=f<798"),
           (b"'visible':hit-22<=f<hit+42",b"'visible':hit-22<=f<hit+63")]
    normalized=new_motion
    for before,after in edits:
        assert old_motion.count(before)==1 and new_motion.count(after)==1
        normalized=normalized.replace(after,before)
    assert normalized==old_motion,'Motion has changes beyond the two exact visibility replacements'
    old_contract=(OLD/'ep01_contract.py').read_bytes();new_contract=(NEW/'ep01_contract.py').read_bytes()
    assert old_contract.count(b"REVISION = 'r05'")==1 and new_contract.count(b"REVISION = 'r06'")==1
    assert new_contract.replace(b"REVISION = 'r06'",b"REVISION = 'r05'")==old_contract
    for name in DEPS:
        if name not in ['ep01_motion.py','ep01_contract.py']:assert old_hashes[name]==new_hashes[name],name
    # Inspect the unchanged literal hit schedule rather than assume its values.
    tree=ast.parse(old_motion.decode());hit_values=None
    for node in ast.walk(tree):
        if isinstance(node,ast.For) and isinstance(node.target,ast.Tuple):
            names=[n.id if isinstance(n,ast.Name) else None for n in node.target.elts]
            if names==['idx','hit','kind']:
                hit_values=ast.literal_eval(node.iter)
    assert hit_values==[(0,285,'wood'),(1,310,'stone'),(2,338,'metal')]
    candidates=set(range(783,798))
    derivation=[{'predicate':'chain','old_end_exclusive':783,'new_end_exclusive':798,'difference':[783,798]}]
    for _,hit,kind in hit_values:
        candidates.update(range(hit+42,hit+63))
        derivation.append({'predicate':kind,'impact':hit,'old_end_exclusive':hit+42,'new_end_exclusive':hit+63,'difference':[hit+42,hit+63]})
    frames=sorted(candidates);assert len(frames)==78
    # REVISION affects the manifest main() only, not any canvas-generating function.
    revision_uses=[]
    for name in DEPS:
        tr=ast.parse((NEW/name).read_text())
        parents={child:parent for parent in ast.walk(tr) for child in ast.iter_child_nodes(parent)}
        for node in ast.walk(tr):
            if isinstance(node,ast.Name) and node.id=='REVISION' and isinstance(node.ctx,ast.Load):
                parent=node;owner=None
                while parent in parents:
                    parent=parents[parent]
                    if isinstance(parent,(ast.FunctionDef,ast.AsyncFunctionDef)):
                        owner=parent.name;break
                revision_uses.append({'file':name,'function':owner,'line':node.lineno})
                assert name=='render.py' and owner=='main','Revision used outside manifest rendering entrypoint'
    old_out=QA/'R06_VISIBILITY_OLD_COMMAND_HASHES.json';new_out=QA/'R06_VISIBILITY_NEW_COMMAND_HASHES.json'
    with tempfile.TemporaryDirectory(prefix='ep01-r06-bounded-') as temp:
        temp=Path(temp);selection=temp/'frames.json';selection.write_text(json.dumps(frames))
        jobs=[]
        for label,root,expected,out in [('r05',OLD,old_hashes,old_out),('r06',NEW,new_hashes,new_out)]:
            copy=temp/label;copy.mkdir()
            for name,h in expected.items():
                raw=(root/name).read_bytes();assert hashlib.sha256(raw).hexdigest()==h
                (copy/name).write_bytes(raw)
            jobs.append((copy,out))
        def run(job):
            subprocess.run([sys.executable,'-I','-B',str(Path(__file__).resolve()),'--worker',str(job[0]),str(selection),str(job[1])],cwd=job[0],check=True)
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:list(pool.map(run,jobs))
    old=json.loads(old_out.read_text());new=json.loads(new_out.read_text())
    assert old['source_hashes']==old_hashes and new['source_hashes']==new_hashes
    assert old['profile']==new['profile']
    changed={mode:[] for mode in ['beauty','no_fx']};rows=[]
    for a,b in zip(old['frames'],new['frames']):
        assert a['frame']==b['frame'];f=a['frame'];row={'frame':f,'modes':{}}
        for mode in changed:
            same=a['modes'][mode]['native_input_sha256']==b['modes'][mode]['native_input_sha256']
            if not same:changed[mode].append(f)
            row['modes'][mode]={'unchanged_native_input':same,'r05':a['modes'][mode],'r06':b['modes'][mode]}
        rows.append(row)
    expected=set(range(327,335))|set(range(380,401))|set(range(783,798))
    unexpected={m:sorted(set(changed[m])-expected) for m in changed}
    assert all(set(v)==expected for v in changed.values()),'Unexpected scope: '+str(changed)
    assert hashes(OLD)==old_hashes and hashes(NEW)==new_hashes,'Live source changed before report'
    result={'schema_version':1,'assessment':'R05_TO_R06_VISIBILITY_BOUNDED_SCOPE','created_utc':datetime.now(timezone.utc).isoformat(),
        'result':'PASS_BOUNDED_INPUT_SCOPE','old_head_sha':frozen['head_sha'],'old_run_id':frozen['run_id'],
        'old_revision':'r05','new_revision':'r06','episode_frame_count':1107,'actual_comparison_frame_count':78,'mode_count':2,'actual_comparison_pairs':156,
        'source_assertions':{'motion_exact_two_replacements':True,'motion_replacements':[{'old':a.decode(),'new':b.decode()} for a,b in edits],
            'contract_revision_only':True,'other_eight_dependencies_byte_identical':True,'revision_name_load_sites':revision_uses,'sources_stable':True},
        'dependencies':[{'file':n,'r05_sha256':old_hashes[n],'r06_sha256':new_hashes[n],'byte_identical':old_hashes[n]==new_hashes[n]} for n in DEPS],
        'candidate_derivation':derivation,'candidate_frames':frames,'candidate_ranges_end_exclusive':ranges(frames),
        'changed_frames_by_mode':changed,'changed_ranges_by_mode_end_exclusive':{m:ranges(v) for m,v in changed.items()},
        'changed_frame_count':len(expected),'unexpected_changed_frames_by_mode':unexpected,
        'candidate_unchanged_frame_count':len(frames)-len(expected),'candidate_unchanged_frames':sorted(candidates-expected),
        'outside_candidate_unchanged_by_source_and_predicate_proof':{'verified':True,'frame_count':1107-len(frames),'actual_canvas_evaluation_performed':False,
            'proof':'Whole motion bytes normalize to frozen r05 by exactly the two visibility literal replacements. Every other render dependency is byte-identical except REVISION metadata. For an integer source frame outside the union of the four proven predicate difference intervals, every changed comparison has the same Boolean result, so scene_state and all drawing inputs are equal. REVISION loads are confined to render.main manifest metadata; assemble_canvas and native backend do not read it. Hence primitive commands, label avoidance and camera are unchanged outside the candidate set.'},
        'combined_unchanged_frame_count':1107-len(expected),'native_profile':old['profile'],'frames':rows,
        'worker_receipts':{'r05':{'file':str(old_out),'sha256':file_hash(old_out)},'r06':{'file':str(new_out),'sha256':file_hash(new_out)}},
        'script':{'file':str(Path(__file__).resolve()),'sha256':file_hash(Path(__file__))},
        'reuse_conditions':['Original archive, source and PNG receipts still require strict verification.','Reuse only equal-input frames at the same native runtime/font/profile.','Changed frames require r06 native rendering and review.','Independent strict merge recomputes every historical selected frame; this bounded proof does not bypass it.'],
        'native_retest':'NOT_PERFORMED_BY_THIS_PROOF','playback_1x':'NOT_TESTED','audio_listening':'NOT_TESTED','quality_approval':'NOT_ASSERTED'}
    out=QA/'R06_VISIBILITY_SCOPE.json';out.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({'report':str(out),'changed_ranges':result['changed_ranges_by_mode_end_exclusive'],'changed_count':len(expected),'candidate_count':len(frames),'unexpected':unexpected},indent=2),flush=True)

if __name__=='__main__':
    if len(sys.argv)>1 and sys.argv[1]=='--worker':worker(*sys.argv[2:])
    else:main()
