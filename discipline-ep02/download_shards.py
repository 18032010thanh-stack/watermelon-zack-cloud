"""Fetch verified same-run artifacts, bind each ZIP to GitHub digest before mux."""
import os,json,hashlib,subprocess,zipfile
from pathlib import Path
repo=os.environ['GITHUB_REPOSITORY'];run=int(os.environ['GITHUB_RUN_ID']);sha=os.environ['GITHUB_SHA']
root=Path('verified_shards');root.mkdir()
cfg=json.loads(Path('discipline-ep02/render_request.json').read_text())
prefix=f"discipline-{cfg['request_id']}-{sha}-"
r=json.loads(subprocess.check_output(['gh','api',f'repos/{repo}/actions/runs/{run}/artifacts?per_page=100']))
ids={x['id']:x for x in r['artifacts'] if x['name'].startswith(prefix)}
assert len(ids)==len(cfg['matrix']),('artifact count',len(ids))
for aid,a in ids.items():
    assert not a['expired'] and a['workflow_run']['id']==run and a['workflow_run']['head_sha']==sha,a['name']
    dest=root/a['name'];dest.mkdir()
    zpath=dest/'download.zip'
    with zpath.open('wb') as out:subprocess.run(['gh','api',f'repos/{repo}/actions/artifacts/{aid}/zip'],stdout=out,check=True)
    h=hashlib.sha256(zpath.read_bytes()).hexdigest()
    assert a.get('digest')=='sha256:'+h,('zip digest',aid)
    with zipfile.ZipFile(zpath) as z:
        assert z.testzip() is None
        assert all(not Path(n).is_absolute() and '..' not in Path(n).parts for n in z.namelist())
        z.extractall(dest)
    zpath.unlink()
    (dest/'download_receipt.json').write_text(json.dumps({'repository':repo,'run_id':run,'artifact_id':aid,'sha256':h,'remote_digest_verified':True,'zip_crc':'PASS'}))
print('Verified original artifact ZIPs:',len(ids))
