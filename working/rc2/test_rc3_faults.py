"""Deterministic orchestration fault tests, real RC2 planner; no local Blender."""
import copy,json,os,shutil,sys,tempfile,time,unittest
from pathlib import Path
from unittest.mock import patch
from PIL import Image
import parallel as rc
import rc3

def fixture():
    ref=dict(run_id=1,artifact='fixture',file='episode.blend',sha256='1'*64)
    return dict(version=1,project='fixture-c',stage='preview',width=360,samples=4,setup_seconds=72.77,target_job_seconds=1000,max_parallel=2,reuse=[],scenes={'episode':ref},audio=dict(ref,file='voice.wav',sha256='2'*64),timeline=[dict(scene='episode',first=1,last=6,count=6,seconds_per_frame=5.18,label='')])

class FaultTests(unittest.TestCase):
    def test_allocate_and_plan(self):
        rows=rc3.allocate_slots([dict(key='C',weight=590),dict(key='D',weight=576)],8)
        self.assertEqual([r['slots'] for r in rows],[4,4])
        p=fixture();p['timeline'][0].update(last=590,count=590)
        for slots in (1,2,4,8):
            q=rc3.choose_plan(p,slots);plan=rc.make_plan(q)
            self.assertEqual(rc.input_binding(p),rc.input_binding(q))
            self.assertEqual(plan['render_frames'],590)
            self.assertEqual(sum(len(j['frames']) for j in plan['matrix']['include']),590)
            self.assertEqual(plan['max_parallel'],slots)
    def test_no_first_frame(self):
        with tempfile.TemporaryDirectory() as d:
            start=time.monotonic()
            code,frames,reason=rc3.run_blender([sys.executable,'-c','import time; time.sleep(30)'],Path(d)/'log',[1],start+5,.2,1)
            self.assertNotEqual(code,0);self.assertEqual(frames,{})
            self.assertEqual(reason,'NO_FIRST_FRAME')
    def test_no_progress_after_frame(self):
        with tempfile.TemporaryDirectory() as d:
            code,frames,reason=rc3.run_blender([sys.executable,'-c',"import time;print('FRAME 1 0.1s',flush=True);time.sleep(30)"],Path(d)/'log',[1,2],time.monotonic()+5,2,.3)
            self.assertEqual(reason,'NO_FRAME_PROGRESS');self.assertEqual(frames,{'1':.1});self.assertNotEqual(code,0)
    def test_renderer_error(self):
        with tempfile.TemporaryDirectory() as d:
            code,frames,reason=rc3.run_blender([sys.executable,'-c',"print('FRAME 1 0.1s',flush=True);raise SystemExit(3)"],Path(d)/'log',[1,2],time.monotonic()+5,2,2)
            self.assertEqual(code,3);self.assertEqual(frames,{'1':.1})
    def test_recover_partial_and_lost_artifact(self):
        p=fixture();identity=rc.identity(p,'episode')
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);a=root/'a';b=root/'b'
            def make(folder,frames,status,bad=None):
                (folder/'post').mkdir(parents=True);hashes={}
                for f in frames:
                    path=folder/'post'/f'k_{f:04d}.png';Image.new('RGB',(360,640),(f,0,0)).save(path)
                    hashes[str(f)]=rc.sha(path) if f!=bad else '0'*64
                rc3.atomic_json(folder/'manifest.json',dict(status=status,scene='episode',identity=identity,frames=hashes))
            make(a,[1,2],'COMPLETE');make(b,[3,4],'PARTIAL',bad=4)
            # The lost runner produced no artifact at all (frames 5 and 6).
            rows={'rc2-fixture-c-original-001':{'folder':a},'rc2-fixture-c-original-002-partial':{'folder':b}}
            with patch.object(rc,'list_artifacts',return_value=rows),patch.object(rc,'fetch',side_effect=lambda row,dst:shutil.copytree(row['folder'],dst)):
                recovered=rc3.collect_reuse(p,[99]);q=rc.make_plan(rc3.choose_plan(recovered,2))
            self.assertEqual(rc.input_binding(p),rc.input_binding(recovered))
            self.assertEqual(q['reuse_frames'],3);self.assertEqual(q['render_frames'],3)
            self.assertEqual({f for j in q['matrix']['include'] for f in j['frames']},{4,5,6})
            self.assertEqual({f for r in recovered['reuse'] for f in r['frames']},{1,2,3})
    def test_atomic(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'manifest.json';rc3.atomic_json(p,{'status':'PARTIAL'});rc3.atomic_json(p,{'status':'COMPLETE'})
            self.assertEqual(rc.read_json(p)['status'],'COMPLETE')
            self.assertFalse(p.with_suffix('.json.tmp').exists())

if __name__=='__main__':unittest.main(verbosity=2)
