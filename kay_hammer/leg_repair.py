"""R07: render only leg correction frames, retain all previously verified source segments."""
from pathlib import Path
import json,sys,math,os,subprocess,shutil
from continuity import leg_frames,changed_frames
import sparse_repair as R
N=2508;P=R.P;GITHUB_SHA=os.environ['GITHUB_SHA'];R06='95400022feaa388ee02580a9abdeebc8bc22f16f';F=[1360,981,604,224];K=R.B
def batch(i):
    f=leg_frames();return f[len(f)*i//8:len(f)*(i+1)//8]
def audit(p):
    R.audit(p)
    r=json.loads(Path(p).read_text());max_knee=0;bad_floor=[];bad_steps=[];floor_min=1e9
    for a,b in zip(r['states'],r['states'][1:]):
        for i,(x,y) in enumerate(zip(a['states'],b['states'])):
            for side in ('near','far'):
                joint=side+'_thigh'
                k=y['joints'][joint][1];d=math.dist(x['joints'][joint][1],k);max_knee=max(max_knee,d)
                floor_min=min(floor_min,k[1]-F[i])
                if k[1]<F[i]-1:bad_floor.append([b['frame'],i,side])
                if d>28:bad_steps.append([b['frame'],i,side,d])
    report={'commit':GITHUB_SHA,'frames':N,'changed_leg_frames':len(leg_frames()),'max_knee_px_per_frame':max_knee,'knee_steps_over_28_px':bad_steps,'knee_center_below_floor':bad_floor,'min_knee_center_above_floor_px':floor_min,'hip_and_ankle_anchors':'unchanged by construction','method':'continuous projected bend plane; no fixed projected length claim'}
    (P/'leg_audit.json').write_text(json.dumps(report,indent=2));print(report)
    assert not bad_steps and not bad_floor and max_knee<22.5,report
def validate_batch(i):
    r=json.loads((P/'receipt.json').read_text())
    assert r['commit']==GITHUB_SHA and r['frames']==batch(i) and not r['collision_risks']
    frames=sorted(int(x.stem) for x in P.glob('*.png'))
    assert frames==batch(i)
def assemble():
    # All R06 shards are immutable and source-pinned. Never rerender them.
    original=Path('original');r06=Path('r06_patches');leg=Path('leg_patches')
    new_frames={}
    for d in leg.iterdir():
        if not d.is_dir():continue
        i=int(d.name.split('_')[-1]);r=json.loads((d/'receipt.json').read_text())
        assert r['commit']==GITHUB_SHA and r['frames']==batch(i) and not r['collision_risks']
        for n in r['frames']:
            p=d/f'{n:06d}.png';assert p.exists() and n not in new_frames;new_frames[n]=p
    assert sorted(new_frames)==leg_frames(),len(new_frames)
    # Convert native Blender PNGs to the exact delivery color matrix once.
    seq=Path('leg_order');seq.mkdir(exist_ok=True);frames=leg_frames()
    for j,n in enumerate(frames):(seq/f'{j:06d}.png').symlink_to(new_frames[n].resolve())
    raw=Path('leg_patch.yuv')
    R.run(['ffmpeg','-nostdin','-v','error','-y','-framerate','60','-i',str(seq/'%06d.png'),'-frames:v',str(len(frames)),'-vf','scale=iw:ih:out_color_matrix=bt709:out_range=tv:flags=lanczos+accurate_rnd,format=yuv420p','-f','rawvideo',str(raw)])
    assert raw.stat().st_size==K*len(frames)
    index={n:k for k,n in enumerate(frames)};records=[];lines=[];new_dir=Path('leg_reconstructed');new_dir.mkdir(exist_ok=True)
    with raw.open('rb') as patch:
        for first in range(0,N,157):
            end=min(first+157,N);base_changed=[n for n in changed_frames() if first<=n<end];changes=[n for n in frames if first<=n<end]
            if base_changed:
                m=list(r06.glob(f'*/{first}/receipt.json'));assert len(m)==1,m
                r=json.loads(m[0].read_text());v=m[0].parent/'part.mp4'
                assert r['base']==R.BASE and r['patch']==R06 and r['changed']==base_changed and r['video_sha256']==R.sha(v)
            else:
                d=original/f'KAY_HAMMER_R05_SHARD_{first}';R.verify_base(d,first);v=d/'part.mp4'
            R.vinfo(v,end-first);source_hash=R.sha(v)
            if changes:
                target=new_dir/f'{first}.mp4'
                dec=subprocess.Popen(['ffmpeg','-nostdin','-v','error','-threads','2','-i',str(v),'-f','rawvideo','-pix_fmt','yuv420p','-'],stdout=subprocess.PIPE)
                enc=subprocess.Popen(['ffmpeg','-nostdin','-v','error','-y','-f','rawvideo','-pix_fmt','yuv420p','-s','1080x1920','-r','60','-i','-','-frames:v',str(end-first),'-c:v','libx264','-crf','8','-preset','fast','-threads','3','-g','120','-keyint_min','120','-sc_threshold','0','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-color_range','tv','-video_track_timescale','15360','-movflags','+faststart',str(target)],stdin=subprocess.PIPE)
                try:
                    for n in range(first,end):
                        b=R.read_exact(dec.stdout,K)
                        if n in index:patch.seek(index[n]*K);b=R.read_exact(patch,K)
                        enc.stdin.write(b)
                    assert not dec.stdout.read(1)
                    enc.stdin.close();assert enc.wait()==0 and dec.wait()==0
                finally:
                    for proc in (enc,dec):
                        if proc.poll() is None:proc.kill();proc.wait()
                R.vinfo(target,end-first);v=target;print('Repaired leg frames',first,len(changes),flush=True)
            lines.extend([f"file '{v.resolve()}'",f'duration {(end-first)/60:.15f}'])
            records.append({'first':first,'last':end-1,'leg_frames':changes,'source_sha256':source_hash,'output_sha256':R.sha(v),'encoding':'CRF8' if changes else 'stream copy'})
    cat=P/'concat.txt';cat.write_text('\n'.join(lines)+'\n');target=P/'KAY_HAMMER_CANDIDATE.mp4'
    R.run(['ffmpeg','-nostdin','-v','error','-y','-f','concat','-safe','0','-i',str(cat),'-i','audio/hammer_original.wav','-map','0:v:0','-map','1:a:0','-c:v','copy','-af','volume=-1.2dB','-c:a','aac','-b:a','256k','-movflags','+faststart',str(target)])
    v=R.vinfo(target,N);assert v['avg_frame_rate']=='60/1'
    a=next(x for x in R.probe(target)['streams'] if x['codec_type']=='audio');assert abs(float(a['duration'])-41.8)<.05
    pts=json.loads(R.run(['ffprobe','-v','error','-select_streams','v:0','-show_frames','-show_entries','frame=best_effort_timestamp_time','-of','json',str(target)],capture_output=True,text=True).stdout)['frames'];assert len(pts)==N
    err=max(abs(float(f['best_effort_timestamp_time'])-i/60) for i,f in enumerate(pts));assert err<.00008
    R.run(['ffmpeg','-nostdin','-v','error','-i',str(target),'-f','null','-'])
    report={'technical_validation':'PASS','artistic_validation':'PENDING_REVIEW','source_r05':R.BASE,'source_r06':R06,'patch_commit':GITHUB_SHA,'frames':N,'fps':60,'duration':41.8,'arm_and_body_patch_frames':len(changed_frames()),'leg_patch_frames':len(frames),'total_distinct_changed_frames':len(set(frames)|set(changed_frames())),'max_cfr_time_error':err,'sha256':R.sha(target),'records':records}
    (P/'assembly_receipt.json').write_text(json.dumps(report,indent=2));cat.unlink()
    print(json.dumps({k:v for k,v in report.items() if k!='records'}))
if __name__=='__main__':
    m=sys.argv[1]
    if m=='frames':print(','.join(map(str,batch(int(sys.argv[2])))))
    elif m=='audit':audit(sys.argv[2])
    elif m=='validate':validate_batch(int(sys.argv[2]))
    elif m=='assemble':assemble()
