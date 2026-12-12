"""R03: immutable frame provenance, reuse exact R02 PNGs outside approved patch."""
import hashlib,json,os,subprocess,zipfile
from pathlib import Path
repo=os.environ['GITHUB_REPOSITORY']
oldrun=48984101509;oldsha='d314daf96ef0c76be57f96037b0aa184dbacc676'
newrun=int(os.environ['GITHUB_RUN_ID']);newsha=os.environ['GITHUB_SHA']
cfg=json.loads(Path('discipline-ep02/render_request.json').read_text())
want={f for s in cfg['matrix'] for f in range(s['start'],s['end_exclusive'])}
assert want=={f for a,b in [(384,501),(675,757),(770,883)] for f in range(a,b)}
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def fetch(run,sha,prefix,expected):
    rows=json.loads(subprocess.check_output(['gh','api',f'repos/{repo}/actions/runs/{run}/artifacts?per_page=100']))['artifacts']
    rows=[a for a in rows if a['name'].startswith(prefix)]
    assert len(rows)==expected,(run,len(rows),expected)
    frames={};ids=[];source_hashes=set();settings=set()
    for a in rows:
        assert not a['expired'] and a['workflow_run']['id']==run and a['workflow_run']['head_sha']==sha
        aid=a['id'];p=Path('shards')/str(aid);p.mkdir(parents=True)
        z=p/'zip.bin'
        with z.open('wb') as out:subprocess.run(['gh','api',f'repos/{repo}/actions/artifacts/{aid}/zip'],stdout=out,check=True)
        assert a['digest']=='sha256:'+digest(z),(aid,'zip digest')
        with zipfile.ZipFile(z) as zf:
            assert zf.testzip() is None
            assert all(not Path(n).is_absolute() and '..' not in Path(n).parts for n in zf.namelist())
            zf.extractall(p)
        z.unlink()
        r=json.loads((p/'receipt.json').read_text())
        assert r['head_sha']==sha and int(r['run_id'])==run and r['status']=='TECHNICAL_PASS' and r['media_decode']=='PASS'
        assert (r['width'],r['height'],r['fps'])==(540,960,30)
        assert not r['missing_frames'] and not r['invalid_frames'] and not r['unexpected_pngs']
        source_hashes.add(r['source']['sha256']);settings.add(r['render_settings_sha256'])
        for entry in r['frames']:
            f=entry['frame'];path=p/entry['file']
            assert f not in frames and path.stat().st_size==entry['bytes'] and digest(path)==entry['sha256']
            frames[f]=(path,entry['sha256'],aid)
        ids.append({'id':aid,'digest':a['digest'],'shard':r['shard_id'],'frame_count':r['actual_count']})
    assert len(source_hashes)==len(settings)==1
    return frames,ids
old,oid=fetch(oldrun,oldsha,'discipline-ep02-preview-r02-'+oldsha+'-',16)
new,nid=fetch(newrun,newsha,'discipline-ep02-preview-r03-patch-'+newsha+'-',len(cfg['matrix']))
assert set(old)==set(range(1107)) and set(new)==want
seq=Path('sequence');seq.mkdir()
provenance=[]
for f in range(1107):
    frame=(new if f in want else old)[f]
    os.link(frame[0],seq/f'frame_{f:06d}.png')
    provenance.append({'frame':f,'sha256':frame[1],'artifact_id':frame[2],'source':'R03' if f in want else 'R02'})
out=Path('delivery');out.mkdir()
subprocess.run(['python3','discipline-ep02/preview_audio.py',str(out/'audio.wav')],check=True)
video=out/'DISCIPLINE_EP02_PREVIEW_R03.mp4'
cmd=['ffmpeg','-hide_banner','-y','-framerate','30','-start_number','0','-i',str(seq/'frame_%06d.png'),'-i',str(out/'audio.wav'),'-map','0:v:0','-map','1:a:0','-af','atrim=duration=36.9,asetpts=PTS-STARTPTS','-c:a','aac','-b:a','192k','-frames:v','1107','-c:v','libx264','-preset','slow','-crf','16','-vf','scale=in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuv420p','-color_range','tv','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-bsf:v','h264_metadata=colour_primaries=1:transfer_characteristics=1:matrix_coefficients=1:video_full_range_flag=0','-movflags','+faststart+write_colr',str(video)]
subprocess.run(cmd,check=True)
subprocess.run(['ffmpeg','-v','error','-xerror','-i',str(video),'-f','null','-'],check=True)
probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-count_frames','-show_streams','-show_format','-of','json',str(video)]))
v=next(s for s in probe['streams'] if s['codec_type']=='video')
assert int(v['nb_read_frames'])==1107 and v['r_frame_rate']==v['avg_frame_rate']=='30/1' and (v['width'],v['height'])==(540,960)
assert v['color_range']=='tv' and v['color_space']==v['color_primaries']==v['color_transfer']=='bt709'
assert abs(float(v['duration'])-36.9)<.001
a=next(s for s in probe['streams'] if s['codec_type']=='audio')
assert abs(float(a['duration'])-36.9)<.06
r={'file':video.name,'sha256':digest(video),'bytes':video.stat().st_size,'full_decode':'PASS','all_frame_hashes':'PASS','old_run':oldrun,'old_sha':oldsha,'new_run':newrun,'new_sha':newsha,'reused_original_pngs':1107-len(want),'new_frames':len(want),'old_artifacts':oid,'new_artifacts':nid,'frame_provenance':provenance,'picture_frames':1107,'duration':36.9,'width':540,'height':960,'fps':30,'ffprobe':probe,'visual_approval':'NOT_ASSERTED'}
(out/'DISCIPLINE_EP02_PREVIEW_R03.verification.json').write_text(json.dumps(r,indent=2))
print(json.dumps({k:r[k] for k in ['sha256','full_decode','all_frame_hashes','reused_original_pngs','new_frames','picture_frames','duration']},indent=2))
