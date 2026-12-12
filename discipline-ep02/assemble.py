#!/usr/bin/env python3
"""Assemble only verified GitHub-produced frames; source video supplies audio only."""
import argparse,hashlib,json,os,subprocess
from pathlib import Path

def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    a=argparse.ArgumentParser();a.add_argument('--artifacts',type=Path,required=True);a.add_argument('--audio',type=Path);a.add_argument('--output',type=Path,required=True);a.add_argument('--head-sha',required=True);a.add_argument('--frames',type=int,default=1107);ns=a.parse_args()
    receipts=sorted(ns.artifacts.rglob('receipt.json'));assert receipts,'No verified shard receipts'
    frames={};settings=set();sources=set();runs=set();identities=[]
    for receipt_path in receipts:
        r=json.loads(receipt_path.read_text())
        if r.get('task_id')!='discipline-ep02-independent-20261212':continue
        if r.get('head_sha')!=ns.head_sha:continue
        assert r['status']=='TECHNICAL_PASS',receipt_path
        binding=json.loads((receipt_path.parent/'download_receipt.json').read_text())
        assert binding['run_id']==int(r['run_id']) and binding['zip_crc']=='PASS' and binding['remote_digest_verified']
        assert binding['repository']=='18032010thanh-stack/watermelon-zack-cloud'
        assert r['media_decode']=='PASS',receipt_path
        assert (r['width'],r['height'],r['fps'])==(540,960,30)
        assert not r['missing_frames'] and not r['invalid_frames']
        settings.add(r['render_settings_sha256']);sources.add(r['source']['sha256']);runs.add(r['run_id'])
        identities.append({'run_id':r['run_id'],'run_attempt':r['run_attempt'],'shard_id':r['shard_id'],'artifact_id':binding['artifact_id'],'artifact_zip_sha256':binding['sha256'],'receipt':str(receipt_path)})
        for e in r['frames']:
            f=e['frame'];p=receipt_path.parent/e['file']
            assert 0<=f<ns.frames and f not in frames,('duplicate/out-of-range',f)
            assert p.stat().st_size==e['bytes'] and digest(p)==e['sha256'],('corrupt frame',f)
            frames[f]=p
    assert set(frames)==set(range(ns.frames)),{'missing':sorted(set(range(ns.frames))-set(frames))}
    assert len(settings)==len(sources)==1,'Mixed render settings/source'
    ns.output.parent.mkdir(parents=True,exist_ok=True)
    sequence=ns.output.parent/(ns.output.stem+'_sequence');sequence.mkdir(exist_ok=True)
    for f,p in sorted(frames.items()):
        target=sequence/f'frame_{f:06d}.png'
        if target.exists():assert digest(target)==digest(p)
        else:os.link(p,target)
    cmd=['ffmpeg','-hide_banner','-y','-framerate','30','-start_number','0','-i',str(sequence/'frame_%06d.png')]
    if ns.audio:cmd+=['-i',str(ns.audio)]
    cmd+=['-map','0:v:0']
    if ns.audio:cmd+=['-map','1:a:0','-af',f'atrim=duration={ns.frames/30:.9f},asetpts=PTS-STARTPTS','-c:a','aac','-b:a','192k']
    # Set both the MP4 colr atom and H.264 VUI. Some FFmpeg builds otherwise
    # retain unknown PNG primaries/transfer metadata after the scale filter.
    cmd+=['-frames:v',str(ns.frames),'-c:v','libx264','-preset','slow','-crf','16','-vf','scale=in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuv420p','-color_range','tv','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-bsf:v','h264_metadata=colour_primaries=1:transfer_characteristics=1:matrix_coefficients=1:video_full_range_flag=0','-movflags','+faststart+write_colr',str(ns.output)]
    subprocess.run(cmd,check=True)
    subprocess.run(['ffmpeg','-v','error','-xerror','-i',str(ns.output),'-f','null','-'],check=True)
    p=subprocess.run(['ffprobe','-v','error','-count_frames','-show_streams','-show_format','-of','json',str(ns.output)],check=True,capture_output=True,text=True)
    probe=json.loads(p.stdout);v=next(s for s in probe['streams'] if s['codec_type']=='video')
    assert int(v['nb_read_frames'])==ns.frames and v['r_frame_rate']=='30/1'
    assert v['avg_frame_rate']=='30/1' and (v['width'],v['height'])==(540,960)
    assert v['codec_name']=='h264' and v['pix_fmt']=='yuv420p'
    assert v['color_range']=='tv' and v['color_space']==v['color_primaries']==v['color_transfer']=='bt709'
    assert v.get('sample_aspect_ratio','1:1')=='1:1'
    assert abs(float(v['duration'])-ns.frames/30)<.001
    audio_source=None
    if ns.audio:
        a=next(s for s in probe['streams'] if s['codec_type']=='audio')
        assert a['codec_name']=='aac' and a['channels']==2
        assert abs(float(a.get('start_time',0)))<.025 and abs(float(a['duration'])-ns.frames/30)<.06
        audio_source={'file':ns.audio.name,'sha256':digest(ns.audio)}
    report={'task_id':'discipline-ep02-independent-20261212','file':ns.output.name,'bytes':ns.output.stat().st_size,'sha256':digest(ns.output),'head_sha':ns.head_sha,'runs':sorted(runs),'shards':identities,'picture_frames':ns.frames,'picture_duration':ns.frames/30,'width':540,'height':960,'fps':30,'full_decode':'PASS','all_frame_hashes':'PASS','frame_coverage':'EXACT','source_pixels_in_render':False,'audio':'temporary original procedural score and SFX, trimmed and AAC encoded' if ns.audio else None,'audio_source':audio_source,'color_pipeline':'Rendered sRGB display code values preserved into BT.709-matrix limited-range H.264; no HDR processing','visual_approval':'REQUIRES_HUMAN_INSPECTION','ffprobe':probe}
    report['assembly_revision']='ep02-preview-adapted-from-v1.1'
    report['assembly_script_sha256']=digest(Path(__file__))
    ns.output.with_suffix('.verification.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
    print(json.dumps({k:report[k] for k in ['file','bytes','sha256','picture_frames','picture_duration','full_decode','all_frame_hashes','frame_coverage']},indent=2))
if __name__=='__main__':main()
