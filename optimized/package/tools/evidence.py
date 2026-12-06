"""Hash-bound preview approval and output verification. Machine checks only."""
import argparse,hashlib,json,subprocess
from pathlib import Path
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def write_manifest(root,meta):
    root=Path(root)
    files={p.relative_to(root).as_posix():sha(p) for p in sorted(root.rglob('*')) if p.is_file() and p.name!='manifest.json'}
    (root/'manifest.json').write_text(json.dumps({**meta,'files':files},indent=2)+'\n')
def verify_manifest(root):
    root=Path(root);m=json.loads((root/'manifest.json').read_text())
    for k,v in m['files'].items():
        p=(root/k).resolve()
        if not p.is_relative_to(root.resolve()) or not p.is_file() or sha(p)!=v:raise ValueError('Bad manifest file: '+k)
    return m
def check_frames(root,ids,width):
    from PIL import Image
    for f in ids:
        p=Path(root)/f'k_{f:04}.png'
        with Image.open(p) as im:
            im.load()
            if im.size!=(width,round(width*16/9)):raise ValueError('Wrong dimensions: '+str(p))
def approval(root,path,slug):
    m=verify_manifest(root);a=json.loads(Path(path).read_text())
    if m.get('stage')!='preview' or m.get('project')!=slug or a.get('decision')!='VISUAL_PASS' or a.get('preview_manifest_sha256')!=sha(Path(root)/'manifest.json') or not str(a.get('reviewer','')).strip() or not str(a.get('review_notes','')).strip():
        raise ValueError('No matching explicit visual approval')
    required={'story','contact','continuous_motion','camera','lighting','continuity','audio_review'}
    if not all(a.get('checks',{}).get(k) is True for k in required):raise ValueError('Missing visual approval checks')
    return m
def main():
    p=argparse.ArgumentParser();sp=p.add_subparsers(dest='cmd',required=True)
    m=sp.add_parser('manifest');m.add_argument('root');m.add_argument('stage');m.add_argument('project');m.add_argument('commit')
    v=sp.add_parser('verify');v.add_argument('root');v.add_argument('stage');v.add_argument('project')
    a=sp.add_parser('approval');a.add_argument('root');a.add_argument('approval');a.add_argument('project')
    f=sp.add_parser('frames');f.add_argument('root');f.add_argument('width',type=int);f.add_argument('ids')
    x=p.parse_args()
    if x.cmd=='manifest':write_manifest(x.root,{'stage':x.stage,'project':x.project,'commit':x.commit,'status':'MACHINE_PASS_VISUAL_REVIEW_PENDING'})
    elif x.cmd=='verify':
        m=verify_manifest(x.root)
        if m.get('stage')!=x.stage or m.get('project')!=x.project:raise ValueError('Wrong upstream stage/project')
    elif x.cmd=='approval':approval(x.root,x.approval,x.project)
    else:check_frames(x.root,[int(v) for v in x.ids.split(',')],x.width)
if __name__=='__main__':main()
