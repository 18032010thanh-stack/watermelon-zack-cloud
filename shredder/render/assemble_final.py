#!/usr/bin/env python3
"""Assemble only verified current-run Blender shards; preserve original AAC."""
import argparse,hashlib,json,subprocess
from pathlib import Path

def run(args):
    subprocess.run([str(x) for x in args],check=True)
def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda:f.read(1048576),b''):h.update(b)
    return h.hexdigest()
def main():
    p=argparse.ArgumentParser();p.add_argument('--shards',required=True,type=Path);p.add_argument('--reference',required=True,type=Path);p.add_argument('--out',required=True,type=Path);a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=True)
    records=[]
    for receipt in a.shards.rglob('request_receipt.json'):
        d=json.loads(receipt.read_text())
        if d.get('request_id')!='shredder-full-r03-20261211' or d.get('mode')!='full':continue
        if d.get('head_sha')!='6df3c353c2d5517db0642f2de7d1e82e516aacc5':raise ValueError('Unexpected render code identity')
        if d.get('technical_validation')!='PASS':raise ValueError('Unverified shard')
        if str(d.get('run_id'))!='48823917685':raise ValueError('Unexpected run identity')
        source=d['source'];assert source['sha256']=='16907368da9dccb46c3e5b19eff2dc9a2f7bbef305633d6c663521ba88ab2415'
        assert d['renderer_version']=='5.0.1'
        video=receipt.parent/d['media']['file'];assert sha(video)==d['media']['sha256']
        render=json.loads((receipt.parent/'render_receipt.json').read_text())
        assert [x['frame']for x in render['frames']]==d['frame_ids']
        assert len(render['frames'])==d['frame_count']==d['media']['frames']
        records.append((d['frame_ids'][0],d,video.resolve()))
    records.sort(key=lambda x:x[0])
    assert len(records)==4,'Expected four validated shards'
    coverage=[f for _,d,_ in records for f in d['frame_ids']]
    assert coverage==list(range(2508)),'Incomplete, overlapping or stale coverage'
    listing=a.out/'verified_shards.txt'
    listing.write_text(''.join("file '"+str(v).replace("'","'\\''")+"'\n"+f"duration {d['frame_count']/60:.12f}\n" for _,d,v in records))
    master=a.out/'SHREDDER_BLENDER_MASTER_RGB_LOSSLESS.mp4'
    run(['ffmpeg','-nostdin','-y','-hide_banner','-loglevel','warning','-f','concat','-safe','0','-i',listing,'-i',a.reference,
        '-map','0:v:0','-map','1:a:0','-c:v','copy','-c:a','copy','-map_metadata','-1','-movflags','+faststart',master])
    final=a.out/'SHREDDER_BLENDER_FINAL_1080P60.mp4'
    video_only=a.out/'.compatibility_video_only.mp4'
    muxed=a.out/'.compatibility_muxed.mp4'
    # Keep the finite video encode separate: -frames:v may otherwise stop
    # output before AAC packets whose tail extends past the final video frame.
    run(['ffmpeg','-nostdin','-y','-hide_banner','-loglevel','warning','-i',master,'-map','0:v:0','-an',
        '-vf','setpts=N/(60*TB),scale=iw:ih:out_color_matrix=bt709:out_range=tv:flags=lanczos+accurate_rnd,format=yuv420p',
        '-frames:v','2508','-r','60','-fps_mode','cfr','-c:v','libx264','-preset','slow','-crf','10','-threads','4',
        '-color_range','tv','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-map_metadata','-1','-movflags','+faststart',video_only])
    # This stream-only mux has no -frames:v, -t or -shortest. Preserve all AAC.
    run(['ffmpeg','-nostdin','-y','-hide_banner','-loglevel','warning',
        '-i',video_only,'-i',a.reference,'-map','0:v:0','-map','1:a:0',
        '-c:v','copy','-c:a','copy','-map_metadata','-1','-movflags','+faststart',muxed])
    muxed.replace(final)
    video_only.unlink()
    manifest={'run_id':48823917685,'render_code_sha':'6df3c353c2d5517db0642f2de7d1e82e516aacc5','frame_coverage':{'first':0,'last':2507,'frames':2508,'gaps':0,'duplicates':0},
        'shards':[{'shard':d['shard'],'frames':d['frame_count'],'sha256':d['media']['sha256'],'wall_seconds':d['wall_seconds'],'attempt':d['run_attempt']}for _,d,_ in records],
        'master':{'file':master.name,'sha256':sha(master),'bytes':master.stat().st_size,'image_processing':'unchanged RGB lossless shard packets; no image recompression'},
        'compatibility':{'file':final.name,'sha256':sha(final),'bytes':final.stat().st_size,'image_processing':'single H264 4:2:0 CRF10 encode at native resolution'},
        'audio':'complete original AAC copied into master and compatibility by separate stream-only muxes without frame/time truncation; packet verification pending',
        'audio_verified':False}
    (a.out/'assembly_manifest.json').write_text(json.dumps(manifest,indent=2));print(json.dumps(manifest,indent=2))
if __name__=='__main__':main()
