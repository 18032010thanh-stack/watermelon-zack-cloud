"""Encode a verified native Blender shard and assemble immutable same-run artifacts."""
import json,sys,hashlib,subprocess,shutil
from pathlib import Path
from fractions import Fraction
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def run(args):subprocess.run([str(v) for v in args],check=True)
def probe(p):
    return json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(p)]))
def verify_video(p,count):
    d=probe(p);v=next(s for s in d['streams'] if s['codec_type']=='video')
    assert (v['width'],v['height'],v['r_frame_rate'],int(v['nb_frames']))==(1080,1920,'60/1',count),v
    assert abs(float(v['duration'])-count/60)<1e-4
    return v
def shard(frames,out,a,b):
    frames=Path(frames);out=Path(out);out.mkdir(parents=True,exist_ok=True)
    rec=json.loads((frames/'receipt.json').read_text());ids=[r['frame'] for r in rec['frames']]
    assert ids==list(range(a,b+1)) and rec['scale']==100 and rec['no_input_video'] and rec['blender']=='5.0.1'
    assert all(sha(frames/f'{r["frame"]:06d}.png')==r['sha256'] for r in rec['frames'])
    video=out/'part.mp4'
    run(['ffmpeg','-nostdin','-v','error','-y','-framerate','60','-start_number',a,'-i',frames/'%06d.png','-frames:v',b-a+1,'-an','-c:v','libx264rgb','-preset','fast','-crf','0','-threads','4','-g','120','-movflags','+faststart',video])
    verify_video(video,b-a+1)
    qa=out/'qa';qa.mkdir(exist_ok=True)
    for n in sorted(set([a,b]+[j for j in (0,60,180,480,540,780,1128,1390,1590,1790,2040,2130,2220,2430,2519) if a<=j<=b])):
        shutil.copyfile(frames/f'{n:06d}.png',qa/f'{n:06d}.png')
    shutil.copyfile(frames/'receipt.json',out/'render_receipt.json')
    d={'first':a,'last':b,'count':b-a+1,'sha256':sha(video),'bytes':video.stat().st_size,'commit':rec['commit'],'run_id':rec['run_id'],'blender':rec['blender'],'render_seconds':rec['seconds']}
    (out/'part.json').write_text(json.dumps(d,indent=2));print(json.dumps(d))
def assemble(root,out,run_id,commit):
    root=Path(root);out=Path(out);out.mkdir(parents=True,exist_ok=True);rows=[]
    for p in root.rglob('part.json'):
        d=json.loads(p.read_text());v=p.with_suffix('.mp4')
        assert d['run_id']==run_id and d['commit']==commit and sha(v)==d['sha256']
        r=json.loads((p.parent/'render_receipt.json').read_text());assert [f['frame'] for f in r['frames']]==list(range(d['first'],d['last']+1))
        rows.append((d['first'],d,v.resolve()))
    rows.sort(key=lambda q:q[0]);assert len(rows)==4
    assert [n for _,d,_ in rows for n in range(d['first'],d['last']+1)]==list(range(2520))
    listing=out/'concat.txt';listing.write_text(''.join("file '"+str(v)+"'\n"+f"duration {d['count']/60:.12f}\n" for _,d,v in rows))
    audio=out/'original_score.wav';run([sys.executable,Path(__file__).with_name('audio.py'),audio])
    master=out/'KAY_EP02_MASTER_RGB.mp4'
    run(['ffmpeg','-nostdin','-v','error','-y','-f','concat','-safe','0','-i',listing,'-i',audio,'-map','0:v:0','-map','1:a:0','-c:v','copy','-c:a','aac','-b:a','256k','-movflags','+faststart',master])
    final=out/'KAY_EP02_THE_COLLAPSE_1080P60.mp4'
    run(['ffmpeg','-nostdin','-v','error','-y','-i',master,'-map','0:v:0','-map','0:a:0','-vf','scale=iw:ih:out_color_matrix=bt709:out_range=tv:flags=lanczos+accurate_rnd,format=yuv420p','-c:v','libx264','-preset','fast','-crf','11','-threads','4','-c:a','copy','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-color_range','tv','-movflags','+faststart',final])
    v=verify_video(final,2520);verify_video(master,2520)
    d=probe(final);a=next(s for s in d['streams'] if s['codec_type']=='audio')
    assert a['codec_name']=='aac' and a['sample_rate']=='44100' and int(a['channels'])==2 and abs(float(a['duration'])-42)<.05
    f=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_frames','-show_entries','frame=best_effort_timestamp','-of','json',str(final)]))['frames'];tb=Fraction(v['time_base'])
    assert len(f)==2520 and all(abs(Fraction(q['best_effort_timestamp'])*tb-Fraction(i,60))<=tb for i,q in enumerate(f))
    run(['ffmpeg','-nostdin','-v','error','-i',final,'-f','null','-'])
    qa=out/'qa';qa.mkdir(exist_ok=True)
    for p in root.rglob('*.png'):shutil.copyfile(p,qa/p.name)
    receipt={'commit':commit,'run_id':run_id,'frames':2520,'fps':60,'resolution':[1080,1920],'duration_seconds':42,'frame_coverage':'PASS','cadence':'PASS','decode':'PASS','audio':'original 42-second stereo AAC score','final_sha256':sha(final),'final_bytes':final.stat().st_size,'master_sha256':sha(master),'master_bytes':master.stat().st_size,'shards':[d for _,d,_ in rows]}
    (out/'receipt.json').write_text(json.dumps(receipt,indent=2));listing.unlink();audio.unlink();print(json.dumps(receipt))
if __name__=='__main__':
    if sys.argv[1]=='shard':shard(sys.argv[2],sys.argv[3],int(sys.argv[4]),int(sys.argv[5]))
    elif sys.argv[1]=='assemble':assemble(*sys.argv[2:6])
    else:raise ValueError(sys.argv)
