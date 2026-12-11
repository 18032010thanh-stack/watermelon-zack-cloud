"""Receive connector-provided artifact URLs, check immutable digest/CRC/media.

Signed URLs are private transient input in receipts, never repository files.
V10 artifact_manager ingests the downloaded ZIP after a fresh status snapshot.
"""
import argparse
import hashlib
import json
import re
import shutil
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
        for src in sorted(dest.glob('*.mp4')):
            out=REVIEW/(('R'+rev.group(1).zfill(2)+'_') if rev else '')
            out=REVIEW/(('R'+rev.group(1).zfill(2)+'_' if rev else '')+src.name)
            shutil.copyfile(src,out);clips.append(str(out))
        result.append({'artifact_id':aid,'name':name,'archive':str(archive),'directory':str(dest),'images':imgs,'videos':clips,'digest_checked':digest,'zip_crc':'PASS'})
    print(json.dumps(result,indent=2))

if __name__=='__main__':main()
