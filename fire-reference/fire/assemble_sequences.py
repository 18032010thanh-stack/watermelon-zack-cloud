"""Accept only matching, complete ordered shards, then concatenate without rerender."""
import argparse
import hashlib
import json
import subprocess
from pathlib import Path

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--input',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    a=p.parse_args()
    receipts=[]
    for rp in a.input.rglob('receipt.json'):
        r=json.loads(rp.read_text())
        if 'start_frame' not in r:continue
        movie=rp.parent/r['file']
        assert hashlib.sha256(movie.read_bytes()).hexdigest()==r['video_sha256']
        assert r['preview_stride']==1 and r['fps']==60
        assert r['source_frames']==list(range(r['start_frame'],r['end_frame_exclusive']))
        receipts.append((r,movie))
    receipts.sort(key=lambda x:x[0]['start_frame'])
    assert receipts and receipts[0][0]['start_frame']==0
    expected=0;identity=None
    for r,pth in receipts:
        assert r['start_frame']==expected,'Gap or duplicate interval'
        expected=r['end_frame_exclusive']
        ident=(r['task'],r['commit'],r['run_id'],r['width'],r['height'],r['fps'])
        if identity is None:identity=ident
        assert ident==identity,'Mixed inputs'
    assert expected==2910,'Incomplete source coverage'
    a.output.mkdir(parents=True,exist_ok=True)
    listing=a.output/'concat.txt'
    listing.write_text(''.join("file '"+str(p.resolve()).replace("'","'\\''")+"'\n" for _,p in receipts))
    movie=a.output/'FIRE_REFERENCE_VISUAL_1080x1920_60fps.mp4'
    subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y','-f','concat','-safe','0','-i',str(listing),'-c','copy','-movflags','+faststart',str(movie)],check=True)
    probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-count_frames','-show_streams','-show_format','-of','json',str(movie)]))
    video=next(s for s in probe['streams'] if s['codec_type']=='video')
    assert int(video['nb_read_frames'])==2910
    assert video['r_frame_rate']=='60/1'
    assert abs(float(video['duration'])-48.5)<.017
    subprocess.run(['ffmpeg','-v','error','-i',str(movie),'-f','null','-'],check=True)
    summary={'task':identity[0],'commit':identity[1],'run_id':identity[2],'frames':2910,'fps':60,'width':1080,'height':1920,'duration_s':48.5,'decode':'PASS','file':movie.name,'sha256':hashlib.sha256(movie.read_bytes()).hexdigest(),'audio':'not present; visual master','user_quality_approval':False,'shards':[r for r,_ in receipts]}
    (a.output/'FINAL_RENDER_RECEIPT.json').write_text(json.dumps(summary,indent=2)+'\n')
    (a.output/'ffprobe.json').write_text(json.dumps(probe,indent=2)+'\n')
    print('FINAL_FRAME_COVERAGE_PASS 2910 frames at60fps')

if __name__=='__main__':main()
