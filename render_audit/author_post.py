"""Production clip post-only adapter. Expects complete, validated raw segments.
Run inside GitHub Actions, with author dependencies installed and source pinned.
No Blender launched. Does not approve a final or generate missing audio.
"""
import argparse, importlib.util, json, os, pathlib, subprocess, sys
from pipeline import digest, require, write

def main():
    p=argparse.ArgumentParser();p.add_argument('engine');p.add_argument('clip');p.add_argument('manifest');p.add_argument('--grade',default='vivid');a=p.parse_args()
    require(os.environ.get('GITHUB_ACTIONS')=='true','GitHub Actions only')
    engine=pathlib.Path(a.engine).resolve();clip=pathlib.Path(a.clip).resolve();m=json.loads(pathlib.Path(a.manifest).read_text())
    sys.path[:0]=[str(engine/'bounce/tools'),str(clip)];spec=importlib.util.spec_from_file_location('story',clip/'story.py');st=importlib.util.module_from_spec(spec);spec.loader.exec_module(st)
    require(st.FPS==m['fps'],'fps mismatch');require(len(st.SEGMENTS)==len(m['segments']),'segment count mismatch')
    for i,(_,t0,t1,*_) in enumerate(st.SEGMENTS):
        f0,f1=st.frames_of(t0,t1);d=clip/'segs'/str(i);r=m['segments'][i];require(r['index']==i and r['frame_count']==f1-f0,'timeline mismatch')
        require(digest(d/'bake.json')==r['bake_sha256'],'bake drift');expected={f'{n:04d}.png' for n in range(1,f1-f0+1)}
        require(set(r['files'])==expected=={x.name for x in (d/'frames').glob('*.png')},f'missing/extra frames segment {i}')
        for name,h in r['files'].items():require(digest(d/'frames'/name)==h,'frame hash mismatch')
    require((clip/'timings.json').is_file() and (clip/'audio'/'vo.wav').is_file(),'voice/timings missing')
    subprocess.run([sys.executable,str(engine/'bounce/tools/story_render.py'),str(clip),'--only-post','--grade',a.grade],check=True)
    v=json.loads(subprocess.check_output(['ffprobe','-v','error','-count_frames','-show_streams','-of','json',str(clip/'out.mp4')],text=True))
    video=next(x for x in v['streams'] if x['codec_type']=='video');audio=next((x for x in v['streams'] if x['codec_type']=='audio'),None)
    require(audio is not None,'missing audio');require(int(video['nb_read_frames'])==sum(s['frame_count'] for s in m['segments']),'frame count after post');require([video['width'],video['height']]==m['resolution'],'resolution mismatch');require(video['r_frame_rate']==f'{m["fps"]}/1','fps mismatch');write(clip/'POST_RECEIPT.json',{'status':'TECHNICAL_POST_COMPLETE','mp4_sha256':digest(clip/'out.mp4'),'video_frames':video['nb_read_frames'],'audio':True})
if __name__=='__main__':main()
