import pathlib as p, zipfile, hashlib, json, shutil, subprocess, os
root=p.Path.cwd()
stage=root/'release_stage'; bundle=root/'release_original'; dest=stage/'WATERMELON_TO_QUARK_V2_RC1'
for x in (stage,bundle):
 if x.exists(): shutil.rmtree(x)
 x.mkdir()
for name in ('watermelon_v2_part1_code_assets.zip','watermelon_v2_part2_models.zip'):
 with zipfile.ZipFile(root/name) as z:
  assert z.testzip() is None
  for info in z.infolist():
   target=(bundle/info.filename).resolve();assert target.is_relative_to(bundle.resolve())
  z.extractall(bundle)
subprocess.run(['sha256sum','-c','ORIGINAL_SHA256.txt'],cwd=bundle,check=True)
kit=dest/'kit';shutil.copytree(bundle/'kit',kit)
subprocess.run(['python3',str(root/'revisions/apply.py')],cwd=kit,check=True)
# Remove obsolete topic examples and obsolete pilot entrypoints; preserve original assets for doctor.
shutil.rmtree(kit/'examples',ignore_errors=True)
for n in ['film.js','story.json','stage.py']:
 (kit/'pilot'/n).unlink(missing_ok=True)
cc=kit/'continuous-cut';cc.mkdir()
for n in ['film.js','cut-ledger.mjs','cut-ledger.test.mjs','story.diagnostic.json']:
 shutil.copy2(root/'continuous-cut'/n,cc/n)
shutil.copy2(root/'packaging/story.production.draft.json',cc/'story.production.draft.json')
shutil.copy2(cc/'story.diagnostic.json',kit/'story.json')
(kit/'timeline.json').write_text(json.dumps({'total':53.4,'lines':[{'i':0,'t0':0,'t1':53.4}],'words':[],'captions':[]}))
(kit/'film.js').write_text("export {ready} from './continuous-cut/film.js';\n")
for n in ('log-check.mjs','log-check.test.mjs'):
 shutil.copy2(root/'packaging'/n,kit/'tools'/n)
# Narrow regression fix for SwiftShader informational metadata, preserving original error gate.
for n,old in [('render.mjs',r"fs.readFileSync(LOG, 'utf8').split('\n').filter((l) => /\[pageerror\]|\[page\] error|shader|ERROR/i.test(l))"),('check.mjs',r"fs.readFileSync('out/render.log', 'utf8').split('\n').filter((l) => /\[pageerror\]|\[page\] error|shader|WebGL: INVALID|ERROR/i.test(l))")]:
 f=kit/n;s=f.read_text();assert s.count(old)==1,n
 val="LOG" if n=='render.mjs' else "'out/render.log'"
 s="import {logProblems} from './tools/log-check.mjs';\n"+s.replace(old,"logProblems(fs.readFileSync("+val+", 'utf8'))")
 f.write_text(s)
# Preserve lockfile dependency versions, add script only.
pkg=kit/'package.json';data=json.loads(pkg.read_text());data['scripts']['log-check']='node tools/log-check.test.mjs';pkg.write_text(json.dumps(data,indent=2)+'\n')
for n in ['SKILL.md','CODEX_PROMPT.md']:
 shutil.copy2(root/'packaging'/n,dest/n)
lic=dest/'LICENSES';lic.mkdir();shutil.copy2(bundle/'CREDITS.md',lic/'CREDITS.md')
shutil.copy2(bundle/'ORIGINAL_SHA256.txt',lic/'ORIGINAL_SHA256.txt')
wf=dest/'.github/workflows';wf.mkdir(parents=True)
s=(root/'.github/workflows/continuous-cut-render.yml').read_text()
a=s.index('      - name: Verify cut contract and original kit')
b=s.index('      - uses: actions/setup-node@v4',a)
s=s[:a]+'''      - name: Prepare standalone kit
        run: |
          cp -a kit production
          node production/continuous-cut/cut-ledger.test.mjs
          node production/tools/log-check.test.mjs
          node --check production/continuous-cut/film.js
'''+s[b:]
s=s.replace("paths: ['continuous-cut/**', '.github/workflows/continuous-cut-render.yml']","paths: ['kit/**', '.github/workflows/continuous-cut-render.yml']")
(wf/'continuous-cut-render.yml').write_text(s)
(dest/'.gitignore').write_text('node_modules/\n.venv/\nproduction/\nout/\nstills/\ndetail-stills/\n__pycache__/\n')
# No original ZIP, old docs, old station film or unrelated topics in active package.
sha=lambda x:hashlib.sha256(x.read_bytes()).hexdigest()
assert all(sha(kit/n)==sha(bundle/'kit'/n) for n in ('engine.js','cam.js','props.js','anatomy.js','voice.py'))
assert sha(cc/'film.js')==sha(root/'continuous-cut/film.js')
manifest={'name':'WATERMELON_TO_QUARK_V2_RC1','scope':'Test A only','status':'RELEASE_CANDIDATE_NOT_VISUALLY_ACCEPTED','source_commit':os.environ['SOURCE_SHA'],'author_source':'zack-d-films-style via original verified split archives','source_archives':{n:sha(root/n) for n in ('watermelon_v2_part1_code_assets.zip','watermelon_v2_part2_models.zip')},'unchanged_core':['engine.js','cam.js','props.js','anatomy.js','voice.py'],'modifications':['story-specific revision overlay for watermelon.js','V6 continuous-cut renderer/ledger/test','narrow SwiftShader log filter in render.mjs/check.mjs','cloud-only standalone diagnostic workflow','consolidated SKILL.md'],'removed':['old production docs','unrelated example gallery','obsolete pilot/station entrypoints'],'evidence':{'V5_run':47610533274,'V6_run':47611353297,'V6_artifact':15971264298,'V6_render_frames':1602,'V6_exit':'2: informational SwiftShader matched shader regex','V6_visual':'not accepted','narration':'draft; mapping to cut ledger not implemented','production_preview_final':'not accepted'},'verification':'original SHA256 verified; syntax and ledger/log regression tests in package job; fresh standalone runtime not yet verified','upload':'extract ZIP and upload individual files including .github; private repository; no single file over 25MB'}
(dest/'MANIFEST.json').write_text(json.dumps(manifest,indent=2)+'\n')
for f in kit.rglob('*'):
 if f.is_file() and f.suffix in ('.js','.mjs'):subprocess.run(['node','--check',str(f)],check=True)
for n in ['continuous-cut/cut-ledger.test.mjs','tools/log-check.test.mjs']:
 subprocess.run(['node',n],cwd=kit,check=True)
files=sorted(x for x in dest.rglob('*') if x.is_file())
assert max(x.stat().st_size for x in files)<25_000_000
(dest/'SHA256.txt').write_text(''.join(sha(x)+'  '+x.relative_to(dest).as_posix()+'\n' for x in files))
subprocess.run(['sha256sum','-c','SHA256.txt'],cwd=dest,check=True)
out=root/'WATERMELON_TO_QUARK_V2_RC1.zip'
with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
 for f in sorted(dest.rglob('*')):
  if f.is_file():z.write(f,f.relative_to(dest).as_posix())
with zipfile.ZipFile(out) as z:
 assert z.testzip() is None
 print('PACKAGE PASS',len(z.namelist()),out.stat().st_size,'bytes',sha(out))
