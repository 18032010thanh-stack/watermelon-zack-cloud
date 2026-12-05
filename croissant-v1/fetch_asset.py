"""Download the real Poly Haven croissant glTF and referenced textures; fail closed."""
import hashlib,json,pathlib,urllib.request,urllib.parse,time
root=pathlib.Path('production/croissant-v1/assets')
root.mkdir(parents=True,exist_ok=True)
ua={'User-Agent':'CroissantPlanckVideo/1.0 (single asset download; Powered by Poly Haven)'}
def get(url):
    for attempt in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url,headers=ua),timeout=75) as f:return f.read()
        except Exception:
            if attempt==2:raise
            time.sleep(2**attempt)
data=json.loads(get('https://api.polyhaven.com/files/croissant'))
item=data['gltf']['2k']['gltf']
url=item['url']
def save(name,data):
    p=(root/name).resolve()
    assert p.is_relative_to(root.resolve()),name
    p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
    return hashlib.sha256(data).hexdigest()
raw=get(url)
manifest={'source':'https://polyhaven.com/a/croissant','license':'CC0','credit':'Poly Haven / Greg Zaal / Dario Barresi','files':{}}
manifest['files']['croissant.gltf']=save('croissant.gltf',raw)
gltf=json.loads(raw)
for entry in gltf.get('buffers',[])+gltf.get('images',[]):
    uri=entry.get('uri')
    if not uri or uri.startswith('data:'):continue
    included=item.get('include',{}).get(uri,{})
    resolved=included.get('url') if isinstance(included,dict) else None
    blob=get(resolved or urllib.parse.urljoin(url,uri))
    expected=included.get('md5') if isinstance(included,dict) else None
    if expected:assert hashlib.md5(blob).hexdigest()==expected,uri
    manifest['files'][uri]=save(urllib.parse.unquote(uri),blob)
assert gltf.get('meshes') and gltf.get('materials'), 'Missing model or materials'
(root/'source.json').write_text(json.dumps(manifest,indent=2))
print('Real scan and textures downloaded:',manifest)
