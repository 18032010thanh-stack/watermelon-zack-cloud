"""Assemble expanded author files + exact current adapters, create checked RC."""
import hashlib,io,json,shutil,subprocess,sys,zipfile
from pathlib import Path
repo=Path(__file__).resolve().parents[1]
out=Path(sys.argv[1]).resolve()
root=out/'ZACK_BLENDER_OPTIMIZED_V1.0-rc1'
root.mkdir(parents=True,exist_ok=False)
original=(repo/'zack-source.zip.part01').read_bytes()+(repo/'zack-source.zip.part02').read_bytes()
assert hashlib.sha256(original).hexdigest()=='745c1954569c7021ddc9306c434ed2759809e0bf65d917c431389dc761fba05f'
source_files={}
with zipfile.ZipFile(io.BytesIO(original)) as outer:
    assert outer.testzip() is None
    for kit in ('zack-3d-short','blender-walk-example','blender-render-farm'):
        with zipfile.ZipFile(io.BytesIO(outer.read('Zack-Blender-Pack/'+kit+'.zip'))) as z:
            assert z.testzip() is None
            for i in z.infolist():
                target=root/'engine'/i.filename
                if not target.resolve().is_relative_to((root/'engine').resolve()):raise ValueError('Unsafe source path')
                if i.is_dir():continue
                data=z.read(i);target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(data)
                source_files[target.relative_to(root).as_posix()]=hashlib.sha256(data).hexdigest()
    (root/'engine'/'HOW_TO_INSTALL.original.txt').write_bytes(outer.read('Zack-Blender-Pack/HOW_TO_INSTALL.txt'))
shutil.copytree(repo/'optimized'/'package',root,dirs_exist_ok=True)
legacy=root/'examples'/'episodes-01-02'/'historical'
shutil.copytree(repo/'zack-blender',legacy/'zack-blender',ignore=shutil.ignore_patterns('__pycache__'))
shutil.copytree(repo/'.github'/'workflows',legacy/'workflows',ignore=shutil.ignore_patterns('zack-package.yml'))
tools=root/'tools'
src=repo/'zack-blender'
for name in ('captions.py','camera_review.py','contact_fit.py','preview_qa.py'):
    shutil.copy2(src/name,tools/name)
v=(src/'voice.py').read_text()
v=v.replace("p.add_argument('--episode');","p.add_argument('--project',type=Path);")
v=v.replace("        for episode in ('01','02'):\n            folder=Path(__file__).resolve().parent/'projects'/episode","        for episode in ('01','02'):\n            folder=Path(__file__).resolve().parents[1]/'examples'/'episodes-01-02'/'historical'/'zack-blender'/'projects'/episode")
v=v.replace("if a.episode not in ('01','02') or not a.out:raise ValueError('Episode/output required')","if not a.project or not a.out:raise ValueError('Project/output required')")
v=v.replace("folder=Path(__file__).resolve().parent/'projects'/a.episode","folder=a.project.resolve()")
v=v.replace("'episode':a.episode","'project':folder.name")
assert 'a.episode' not in v and 'folder=a.project.resolve()' in v
(tools/'voice.py').write_text(v)
q=tools/'preview_qa.py'
q.write_text(q.read_text().replace("type=int,choices=[12,14]","type=int"))
for p in root.rglob('*.py'):
    if p.is_file():compile(p.read_bytes(),str(p),'exec')
for p,args in [(tools/'voice.py',['--self-test']),(tools/'contact_fit.py',[]),(legacy/'zack-blender'/'compile_cues.py',['--self-test']),(legacy/'zack-blender'/'prepare.py',['--self-test']),(legacy/'zack-blender'/'risk-gates.py',['self-test'])]:
    subprocess.run([sys.executable,str(p),*args],check=True,cwd=root)
for rel,digest in source_files.items():assert hashlib.sha256((root/rel).read_bytes()).hexdigest()==digest
(root/'SOURCE_MANIFEST.json').write_text(json.dumps({'original_sha256':hashlib.sha256(original).hexdigest(),'files':source_files,'status':'ORIGINAL_FILES_PRESERVED'},indent=2))
for p in root.rglob('__pycache__'):shutil.rmtree(p)
files=sorted(p for p in root.rglob('*') if p.is_file())
(root/'SHA256.txt').write_text(''.join(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+p.relative_to(root).as_posix()+'\n' for p in files))
subprocess.run([sys.executable,str(root/'tests'/'check_package.py')],check=True,cwd=root)
target=out/'ZACK_BLENDER_OPTIMIZED_V1.0-rc1.zip'
with zipfile.ZipFile(target,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
    for p in sorted(root.rglob('*')):
        if p.is_file():z.write(p,p.relative_to(root))
with zipfile.ZipFile(target) as z:assert z.testzip() is None
(out/'ZACK_BLENDER_OPTIMIZED_V1.0-rc1.zip.sha256').write_text(hashlib.sha256(target.read_bytes()).hexdigest()+'  '+target.name+'\n')
print('PACKAGE STATIC/INTEGRITY PASS',target,target.stat().st_size,'Original files:',len(source_files))
