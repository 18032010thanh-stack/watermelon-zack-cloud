"""Patch only R06 motion frames into verified R05 render shards.
Original unmodified H.264 shards are stream-copied. Affected shards are reconstructed
from their decoded YUV frames and new Blender PNGs, encoded at CRF 8."""
from pathlib import Path
import json,subprocess,os,hashlib,sys,math,re,shutil
from continuity import changed_frames
N=2508;W=1080;H=1920;FPS=60;B=W*H*3//2
BASE='f2f50e40291fd177a62b7b348dbb7d53153f8d69';PATCH=os.environ['GITHUB_SHA']
GROUPS=[[471],[314],[157],[1099,1570],[942,2041],[785,1884],[1256,628],[1727,2198]]
P=Path('output');P.mkdir(exist_ok=True)
def sha(p):
    with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def run(a,**kw):return subprocess.run(a,check=True,**kw)
def probe(p):return json.loads(run(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(p)],capture_output=True,text=True).stdout)
def vinfo(p,n):
    v=next(s for s in probe(p)['streams'] if s['codec_type']=='video')
    assert (int(v['nb_frames']),v['width'],v['height'],v['r_frame_rate'],v['pix_fmt'])==(n,W,H,'60/1','yuv420p'),(p,v)
    return v
def verify_base(p,first):
    r=json.loads((p/'receipt.json').read_text());end=min(first+157,N)
    assert r['commit']==BASE and r['frames']==list(range(first,end)) and not r['collision_risks']
    vinfo(p/'part.mp4',end-first)
    return r
def frames_for(g):return [n for n in changed_frames() if (n//157)*157 in GROUPS[g]]
def read_exact(pipe,n):
    data=bytearray()
    while len(data)<n:
        b=pipe.read(n-len(data))
        if not b:break
        data.extend(b)
    assert len(data)==n,('short frame',len(data),n)
    return data
def patch_group(g):
    frames=frames_for(g);rr=json.loads((P/'receipt.json').read_text())
    assert rr['commit']==PATCH and rr['frames']==frames and not rr['collision_risks'],rr.get('collision_risks')
    seq=Path('patch_order');seq.mkdir(exist_ok=True)
    for j,n in enumerate(frames):
        (seq/f'{j:06d}.png').symlink_to((P/f'{n:06d}.png').resolve())
    raw=Path('patch.yuv')
    run(['ffmpeg','-nostdin','-v','error','-y','-framerate','60','-i',str(seq/'%06d.png'),'-frames:v',str(len(frames)),'-vf','scale=iw:ih:out_color_matrix=bt709:out_range=tv:flags=lanczos+accurate_rnd,format=yuv420p','-f','rawvideo',str(raw)])
    assert raw.stat().st_size==B*len(frames)
    index={n:k for k,n in enumerate(frames)}
    out=Path('patched');out.mkdir(exist_ok=True)
    with raw.open('rb') as patch:
        for first in GROUPS[g]:
            orig=Path('original')/f'KAY_HAMMER_R05_SHARD_{first}'
            r=verify_base(orig,first);end=min(first+157,N);d=out/str(first);d.mkdir(exist_ok=True)
            v=orig/'part.mp4';target=d/'part.mp4'
            dec=subprocess.Popen(['ffmpeg','-nostdin','-v','error','-threads','2','-i',str(v),'-f','rawvideo','-pix_fmt','yuv420p','-'],stdout=subprocess.PIPE)
            enc=subprocess.Popen(['ffmpeg','-nostdin','-v','error','-y','-f','rawvideo','-pix_fmt','yuv420p','-s',f'{W}x{H}','-r','60','-i','-','-frames:v',str(end-first),'-c:v','libx264','-crf','8','-preset','fast','-threads','3','-g','120','-keyint_min','120','-sc_threshold','0','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-color_range','tv','-video_track_timescale','15360','-movflags','+faststart',str(target)],stdin=subprocess.PIPE)
            changed=[]
            try:
                for n in range(first,end):
                    b=read_exact(dec.stdout,B)
                    if n in index:
                        patch.seek(index[n]*B);b=read_exact(patch,B);changed.append(n)
                    enc.stdin.write(b)
                assert not dec.stdout.read(1)
                enc.stdin.close();assert enc.wait()==0 and dec.wait()==0
            finally:
                for proc in (enc,dec):
                    if proc.poll() is None:proc.kill();proc.wait()
            vinfo(target,end-first)
            (d/'receipt.json').write_text(json.dumps({'first':first,'last':end-1,'base':BASE,'patch':PATCH,'changed':changed,'source_sha256':sha(v),'video_sha256':sha(target),'rendered_patch_frame_hashes':{str(n):sha(P/f'{n:06d}.png') for n in changed},'collision_risks':[]},indent=2))
            print('patched shard',first,len(changed),flush=True)
    # Save selected actual Blender frames; full per-frame hashes stay in receipts.
    q=out/'qa';q.mkdir(exist_ok=True)
    for n in frames:
        if n%5==0 or n==frames[0] or n==frames[-1]:shutil.copy2(P/f'{n:06d}.png',q/f'{n:06d}.png')
    shutil.copy2(P/'receipt.json',out/'patch_render_receipt.json')
def assemble():
    actual={};all_changed=[];records=[];lines=[]
    for first in range(0,N,157):
        end=min(first+157,N);changed=[n for n in changed_frames() if first<=n<end]
        if changed:
            matches=list(Path('patch_artifacts').glob(f'*/{first}/receipt.json'));assert len(matches)==1,matches
            r=json.loads(matches[0].read_text());v=matches[0].parent/'part.mp4'
            assert r['base']==BASE and r['patch']==PATCH and r['changed']==changed and r['video_sha256']==sha(v) and not r['collision_risks']
            all_changed+=r['changed'];records.append(r)
        else:
            d=Path('original')/f'KAY_HAMMER_R05_SHARD_{first}';verify_base(d,first);v=d/'part.mp4';records.append({'first':first,'last':end-1,'changed':[],'video_sha256':sha(v),'encoding':'stream copied'})
        vinfo(v,end-first);lines.extend([f"file '{v.resolve()}'",f'duration {(end-first)/60:.15f}'])
    assert sorted(all_changed)==changed_frames()
    aud=Path('audio/hammer_original.wav')
    assert aud.is_file()
    cat=P/'concat.txt';cat.write_text('\n'.join(lines)+'\n')
    target=P/'KAY_HAMMER_CANDIDATE.mp4'
    run(['ffmpeg','-nostdin','-v','error','-y','-f','concat','-safe','0','-i',str(cat),'-i',str(aud),'-map','0:v:0','-map','1:a:0','-c:v','copy','-af','volume=-1.2dB','-c:a','aac','-b:a','256k','-movflags','+faststart',str(target)])
    v=vinfo(target,N);assert v['avg_frame_rate']=='60/1'
    a=next(x for x in probe(target)['streams'] if x['codec_type']=='audio');assert abs(float(a['duration'])-41.8)<.05
    pts=json.loads(run(['ffprobe','-v','error','-select_streams','v:0','-show_frames','-show_entries','frame=best_effort_timestamp_time','-of','json',str(target)],capture_output=True,text=True).stdout)['frames'];assert len(pts)==N
    err=max(abs(float(f['best_effort_timestamp_time'])-i/60) for i,f in enumerate(pts));assert err<.00008
    run(['ffmpeg','-nostdin','-v','error','-i',str(target),'-f','null','-'])
    report={'technical_validation':'PASS','artistic_validation':'PENDING_REVIEW','base_commit':BASE,'patch_commit':PATCH,'frames':N,'fps':60,'duration':41.8,'changed_frames':len(all_changed),'unchanged_frames':N-len(all_changed),'max_cfr_time_error':err,'sha256':sha(target),'audio_gain_db':-1.2,'records':records,'encoding':'affected shards CRF 8; unaffected shards stream copy; no resolution reduction'}
    (P/'assembly_receipt.json').write_text(json.dumps(report,indent=2));cat.unlink();print(json.dumps({k:v for k,v in report.items() if k!='records'}))
def audit(p):
    r=json.loads(Path(p).read_text());assert r['commit']==PATCH and r['frames']==list(range(N)) and len(r['states'])==N and not r['collision_risks'],r['collision_risks'][:30]
    max_w=0;max_h=0;flags=[]
    for a,b in zip(r['states'],r['states'][1:]):
        for i,(x,y) in enumerate(zip(a['states'],b['states'])):
            max_h=max(max_h,math.dist(x['head'],y['head']))
            for arm in ('near','far'):
                step=math.dist(x['joints'][arm+'_fore'][1],y['joints'][arm+'_fore'][1]);max_w=max(max_w,step)
                if step>28:flags.append([b['frame'],i,arm,step])
    report={'source':PATCH,'frames':N,'collision_warnings':len(r['collision_risks']),'max_wrist_px_per_frame':max_w,'max_head_px_per_frame':max_h,'wrist_steps_over_28_px':flags,'changed_frames':len(changed_frames())}
    (P/'continuity_audit.json').write_text(json.dumps(report,indent=2));print(report)
    assert not flags and max_h<13,report
if __name__=='__main__':
    mode=sys.argv[1]
    if mode=='frames':print(','.join(map(str,frames_for(int(sys.argv[2])))))
    elif mode=='groups':print(' '.join(map(str,GROUPS[int(sys.argv[2])])))
    elif mode=='patch':patch_group(int(sys.argv[2]))
    elif mode=='assemble':assemble()
    elif mode=='audit':audit(sys.argv[2])
