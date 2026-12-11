"""Receive connector-provided artifact URLs, check immutable digest/CRC/media.

Signed URLs are private transient input in receipts, never repository files.
V10 artifact_manager ingests the downloaded ZIP after a fresh status snapshot.
"""
import argparse
import hashlib
import json
import re
import shutil
import subprocess
import urllib.request
import zipfile
from pathlib import Path
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
REVIEW=ROOT.parent/'deliverables'/'FIRE_PRODUCTION_REVIEW'

def main():
    p=argparse.ArgumentParser();p.add_argument('manifest',type=Path);a=p.parse_args()
    records=json.loads(a.manifest.read_text())
    if isinstance(records,dict):records=[records]
    REVIEW.mkdir(parents=True,exist_ok=True)
    result=[]
    for d in records:
        aid=int(d['artifact_id']);name=d['name'];digest=d['digest'].removeprefix('sha256:')
        archive=ROOT/'output'/f'artifact_{aid}.zip'
        if not archive.exists() or hashlib.sha256(archive.read_bytes()).hexdigest()!=digest:
            with urllib.request.urlopen(d['url'],timeout=40) as response:raw=response.read()
            assert hashlib.sha256(raw).hexdigest()==digest,'API digest mismatch'
            archive.write_bytes(raw)
        assert archive.stat().st_size==d['bytes'],'API size mismatch'
        dest=ROOT/'output'/name
        with zipfile.ZipFile(archive) as z:
            assert z.testzip() is None,'ZIP CRC failure'
            for n in z.namelist():assert not Path(n).is_absolute() and '..' not in Path(n).parts
            z.extractall(dest)
        imgs=[]
        rev=re.search(r'fire-r(\d+)',name)
        for src in sorted(dest.glob('FIRE_F*.png')):
            with Image.open(src) as im:
                im.load();assert im.size==(1080,1920)
            out=REVIEW/(src.name.replace('FIRE_','FIRE_R'+rev.group(1).zfill(2)+'_') if rev else src.name)
            shutil.copyfile(src,out);imgs.append(str(out))
        clips=[]
        video_checks=[]
        for src in sorted(dest.glob('*.mp4')):
            receipt_path=dest/'receipt.json'
            if not receipt_path.exists():receipt_path=dest/'FINAL_RENDER_RECEIPT.json'
            receipt=json.loads(receipt_path.read_text())
            expected_hash=receipt.get('video_sha256',receipt.get('sha256'))
            assert hashlib.sha256(src.read_bytes()).hexdigest()==expected_hash,'Video receipt hash mismatch'
            if d.get('head_sha'):assert receipt['commit']==d['head_sha'],'Wrong render commit'
            if d.get('run_id'):assert str(receipt['run_id'])==str(d['run_id']),'Wrong render run'
            probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-count_frames',
                '-select_streams','v:0','-show_streams','-of','json',str(src)]))
            stream=probe['streams'][0]
            assert (stream['width'],stream['height'])==(1080,1920),'Wrong video dimensions'
            assert int(stream['nb_read_frames'])==receipt.get('output_frame_count',receipt.get('frames'))
            assert stream['r_frame_rate']==str(receipt['fps'])+'/1','Wrong video frame rate'
            subprocess.run(['ffmpeg','-v','error','-xerror','-i',str(src),'-f','null','-'],check=True)
            out=REVIEW/(('R'+rev.group(1).zfill(2)+'_' if rev else '')+src.name)
            shutil.copyfile(src,out);clips.append(str(out))
            video_checks.append({'file':out.name,'frames':int(stream['nb_read_frames']),
                                 'fps':receipt['fps'],'decode':'PASS'})
        result.append({'artifact_id':aid,'name':name,'archive':str(archive),'directory':str(dest),
                       'images':imgs,'videos':clips,'video_checks':video_checks,
                       'digest_checked':digest,'zip_crc':'PASS'})
    print(json.dumps(result,indent=2))

if __name__=='__main__':main()
