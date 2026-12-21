"""Verify checkout, pins, assets and timelines without rendering or changing authored data."""
from pathlib import Path
import sys,json,hashlib,os,subprocess as sp
root=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(root/'rewind'),str(root/'r01_newspaper/production')]
from common import verify_author
from control import signature,schedule,read,shots,base
from plan import sha
author=Path(os.environ.get('R01_AUTHOR_ROOT',root/'author')).resolve()
os.chdir(root)
print(verify_author(author))
manifest=read(root/'master_v2/ASSET_MANIFEST.json')
for row in manifest['items']:
 path=row['path'];p=(author/path[7:]) if path.startswith('author/') else root/path
 if p.is_file():actual=sha(p)
 else:
    assert p.is_dir(),p
    files=sorted(f for f in p.rglob('*') if f.is_file() and '__pycache__' not in f.parts)
    actual=hashlib.sha256(''.join(f.relative_to(p).as_posix()+' '+sha(f)+'\n' for f in files).encode()).hexdigest()
 assert actual==row['sha256'],path
assert shots==read(base/'SHOT_MANIFEST.json')
assert {i for q in shots for i in range(q['start'],q['end'])}==set(range(14400))
print('verified inputs',len(manifest['items']),'shots',len(shots),'identity',signature())
if (base/'dispatch.json').exists():
 req=read(base/'dispatch.json')
 assert req['identity']==signature()
 print('production parts',len(schedule(req['limits'])))
