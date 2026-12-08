"""Optional per-episode bake using the existing author helper contract. GitHub Actions only."""
import argparse,json,os,sys,subprocess,math
from pathlib import Path
import parallel as rc
import rc3

def main():
    a=argparse.ArgumentParser()
    for k in ['key','source-run','artifact','file','config','output']:a.add_argument('--'+k,required=True)
    x=a.parse_args();assert os.environ.get('GITHUB_ACTIONS')=='true'
    p=rc3.load_source(int(x.source_run),x.artifact,x.file);cfg=json.loads(x.config)
    assert p['project']==x.key and p['stage']=='preview' and len(p['scenes'])==1
    script=Path(cfg['script']);assert rc.safe_rel(str(script)) and str(script).startswith('working/rc2/episodes/') and script.is_file()
    episode=cfg['episode'];assert rc.ident(episode)
    scene=cfg.get('source_scene',dict(run_id=47667908519,artifact='a2-author-clean-scene',file='author-clean-packed.blend',sha256='5b51abc5ca532a213d86063a9a6398f0becde765589ea35922a6c702d47a78f6'))
    refs=[rc.RUNTIME,scene,p['audio']];rows=rc.resolve_refs(refs);root=Path('bake-work');root.mkdir()
    for ref,name in zip(refs,('runtime','source','audio')):rc.fetch(rows[ref['run_id']][ref['artifact']],root/name)
    archive=rc.checked_file(root/'runtime',rc.RUNTIME);blend=rc.checked_file(root/'source',scene);rc.checked_file(root/'audio',p['audio'])
    runtime=root/'rc';rc.safe_extract(archive,runtime)
    subprocess.run(['python',str(runtime/'tests/check_package.py')],check=True)
    subprocess.run(['bash','working/rc2/install_blender.sh'],check=True)
    author=list((runtime/'engine').rglob('kitchen_shots.py'));assert len(author)==1
    timeline=root/'audio'/cfg.get('timeline_file','timeline.json');t=rc.read_json(timeline);assert t['episode']==episode
    out=Path('baked').resolve();out.mkdir()
    subprocess.run(['/tmp/blender/blender','-b',str(blend.resolve()),'--python-exit-code','1','-P',str(script.resolve()),'--',str(author[0].resolve()),str(out),episode,str(timeline.resolve())],check=True)
    m=rc.read_json(out/'manifest.json');assert m['episode']==episode and m['fps']==30 and m['frames']==math.ceil(t['duration']*30)
    assert all(1<=s['first']<=s['last']<=m['frames'] for s in p['timeline'])
    assert (out/'episode.blend').stat().st_size>0
    m['blend_sha256']=rc.sha(out/'episode.blend');rc3.atomic_json(out/'manifest.json',m)
    key=next(iter(p['scenes']))
    p['scenes'][key]=dict(run_id=int(os.environ['GITHUB_RUN_ID']),artifact='rc3-bake-'+x.key,file='episode.blend',sha256=m['blend_sha256'])
    p['reuse']=[];p.pop('approval',None)
    rc3.atomic_json(x.output,p)
if __name__=='__main__':main()
