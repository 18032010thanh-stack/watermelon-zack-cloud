"""Assemble verified EP01 shards, add audio, then subtitles as final postproduction."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess

ap=argparse.ArgumentParser();ap.add_argument('--inputs',required=True);ap.add_argument('--out',required=True);args=ap.parse_args()
root=Path(__file__).resolve().parents[1];inputs=Path(args.inputs).resolve();out=Path(args.out).resolve();out.mkdir(parents=True,exist_ok=True)
cfg=json.loads((root/'production/run_config.json').read_text());assert cfg['phase']=='production'
receipts=[]
for file in inputs.rglob('receipt.json'):
    r=json.loads(file.read_text());r['_dir']=str(file.parent);receipts.append(r)
by_id={r['job']['id']:r for r in receipts}
expected_ids={j['id'] for j in cfg['jobs']};assert set(by_id)==expected_ids
ordered=sorted(cfg['jobs'],key=lambda j:j['start']);coverage=[];heads=set();identities=set()
for job in ordered:
    r=by_id[job['id']];assert r['task_id']==cfg['task_id'] and r['phase']=='production'
    assert r['frame_count']==job['end']-job['start']+1
    assert r['resolution']==cfg['resolution'] and r['fps']==24
    identities.add(r['render_identity'])
    heads.add(r['repo_head']);coverage.extend(range(job['start'],job['end']+1))
assert len(heads)==1 and len(identities)==1 and coverage==list(range(1,2281))
concat=out/'concat.txt'
concat.write_text(''.join("file '"+str(Path(by_id[j['id']]['_dir'])/(j['id']+'.mp4'))+"'\n" for j in ordered))

def run(cmd):subprocess.run(list(map(str,cmd)),check=True)
silent=out/'EP01_picture.mp4'
run(['ffmpeg','-hide_banner','-loglevel','warning','-y','-f','concat','-safe','0','-i',concat,'-c','copy',silent])
mix=root/'audio/EP01_audio_mix.wav'
if not mix.exists():mix=root/'audio/EP01_audio_mix.mp3'
assert mix.exists(),'Final action/ambience/TTS mix is required; no silent fallback.'
clean=out/'EP01_clean.mp4'
run(['ffmpeg','-hide_banner','-loglevel','warning','-y','-i',silent,'-i',mix,'-map','0:v:0','-map','1:a:0',
     '-c:v','copy','-c:a','aac','-b:a','192k','-t','95','-movflags','+faststart',clean])
subtitle=root/'audio/EP01_captions_vi_phrases.srt';assert subtitle.exists()
# Subtitle placement is ordinary postproduction; no face-occlusion analysis or per-frame review.
final=out/'EP01_Gravity_Village_VI.mp4'
style='FontName=DejaVu Sans,FontSize=22,Outline=2,Shadow=0,MarginV=26,Alignment=2'
filter_text="subtitles='"+str(subtitle)+"':force_style='"+style+"'"
credits='Rope by J-Toastie (https://poly.pizza/m/dkNzi6oDQj); Kite by Poly by Google (https://poly.pizza/m/8Qq-NaPoBt6). CC BY 3.0 (https://creativecommons.org/licenses/by/3.0/). Models transformed and animated for EP01. Full sources in accompanying attribution files.'
run(['ffmpeg','-hide_banner','-loglevel','warning','-y','-i',clean,'-vf',filter_text,
     '-c:v','libx264','-preset','medium','-crf','16','-pix_fmt','yuv420p','-c:a','copy',
     '-metadata','title=EP01 — Ngôi làng có trọng lực đảo ngược','-metadata','comment='+credits,
     '-movflags','+faststart',final])
run(['ffmpeg','-hide_banner','-loglevel','error','-i',final,'-f','null','-'])
probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(final)]))
v=next(s for s in probe['streams'] if s['codec_type']=='video');a=next(s for s in probe['streams'] if s['codec_type']=='audio')
assert int(v['nb_frames'])==2280 and v['r_frame_rate']=='24/1'
width,height=map(int,cfg['resolution'].split('x'))
assert (int(v['width']),int(v['height']))==(width,height)
assert int(a['sample_rate'])==48000
assert abs(float(probe['format']['duration'])-95)<0.1
(out/'ffprobe_final.json').write_text(json.dumps(probe,indent=2))
(out/'assembly_receipt.json').write_text(json.dumps({'task_id':cfg['task_id'],'head':next(iter(heads)),'render_identity':next(iter(identities)),'frames':2280,'fps':24,'seconds':95,'resolution':cfg['resolution'],'subtitles':'postproduction; phrase timings within measured TTS','visual_status':'REQUIRES_FINAL_REVIEW','shards':expected_ids and sorted(expected_ids)},indent=2))
shutil.copy2(subtitle,out/subtitle.name)
shutil.copy2(root/'assets/ATTRIBUTION.md',out/'ASSET_ATTRIBUTION.md')
audio_attribution=root/'audio/AUDIO_ATTRIBUTION.md'
if audio_attribution.exists():shutil.copy2(audio_attribution,out/audio_attribution.name)
silent.unlink()
