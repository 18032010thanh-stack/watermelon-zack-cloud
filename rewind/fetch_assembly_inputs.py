"""Materialize the frozen assembly inputs; never render or infer missing ranges."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path, PurePosixPath
import json, os, stat, subprocess, tempfile, zipfile
from control import batch, schedule, recovery_parts

REPO = '18032010thanh-stack/watermelon-zack-cloud'
ORIGINAL = 50827485259
REPAIRED = 51054039879
FIXED_IDS = {'recovery-RC050_REC00': 17552919444,
             'recovery-RC050_REC01': 17552718128,
             'recovery-RC050_REC02': 17550664981}
def artifact_pages(run):
 for page in range(1, 21):
    raw = subprocess.check_output(['gh','api',f'repos/{REPO}/actions/runs/{run}/artifacts?per_page=100&page={page}'])
    items = json.loads(raw)['artifacts']
    yield items
    if len(items)<100: return
 raise RuntimeError('Unexpected artifact pagination length')
def validate_names(pages, names):
 result = {}
 for items in pages:
    for entry in items:
      n = entry['name']
      if entry.get('expired') or n not in names: continue
      if n in result:
         raise ValueError(('Duplicate artifact', n))
      result[n] = int(entry['id'])
 if result.keys()!=names:
    raise ValueError(('Missing artifact names', sorted(names-result.keys())))
 return result
def safe_extract(source, dest, scope):
 with zipfile.ZipFile(source) as z:
    members = z.infolist()
    if not members: raise ValueError('Empty artifact')
    seen=set()
    for info in members:
      p=PurePosixPath(info.filename)
      if (not p.parts or p.is_absolute() or '..' in p.parts or '\\' in info.filename
          or stat.S_ISLNK(info.external_attr >> 16) or p in seen):
         raise ValueError(('Unexpected ZIP member', info.filename))
      if scope and (p.parts[0]!=scope or (len(p.parts)==1 and not info.is_dir())):
         raise ValueError(('Unexpected input layout', scope, info.filename))
      seen.add(p)
    if scope and PurePosixPath(scope, 'part.mp4') not in seen:
       raise ValueError(('Artifact has no part.mp4',scope))
    z.extractall(dest)
def download(spec):
 name, artifact_id, dest, scope = spec
 with tempfile.TemporaryDirectory() as tmp:
    path=Path(tmp)/'artifact.zip'
    with path.open('wb') as f:
      subprocess.run(['gh','api',f'repos/{REPO}/actions/artifacts/{artifact_id}/zip'],stdout=f,check=True)
    safe_extract(path,dest,scope)
 return name
def main():
 if os.environ.get('GITHUB_REPOSITORY')!=REPO: raise ValueError('Wrong repository')
 jobs = schedule(batch()['limits'])
 missing = next(j for j in jobs if j['key']=='RC050_0001')
 picture = {'film-'+j['key'] for j in jobs if j!=missing}
 assert len(picture)==145
 assert set(FIXED_IDS)=={'recovery-'+p['key'] for p in recovery_parts(missing)}
 originals = validate_names(artifact_pages(ORIGINAL), picture|{'bake-evidence'})
 assert originals.pop('bake-evidence')==17448902515
 rebuilt = validate_names(artifact_pages(REPAIRED), set(FIXED_IDS))
 assert rebuilt==FIXED_IDS
 audio = validate_names(artifact_pages(50824484336), {'sound-50824484336'})
 assert audio['sound-50824484336']==17447043708
 tasks = [(n,i,'media',n.removeprefix('film-')) for n,i in sorted(originals.items())]
 tasks += [(n,i,'repair',n.removeprefix('recovery-')) for n,i in sorted(rebuilt.items())]
 tasks += [('bake-evidence',17448902515,'rewind',None),('sound-50824484336',17447043708,'sound',None)]
 print(f'Verified {len(originals)} original parts and {len(rebuilt)} replacement subparts before download',flush=True)
 with ThreadPoolExecutor(max_workers=8) as pool:
    for n in pool.map(download,tasks):
       print(f'Fetched {n}',flush=True)
if __name__=='__main__':
 main()
