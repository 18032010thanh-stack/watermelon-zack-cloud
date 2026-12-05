"""Download the real Poly Haven croissant glTF and referenced textures; fail closed."""
import hashlib,json,pathlib,urllib.request,urllib.parse,time
root=pathlib.Path('production/onion-v1/assets')
root.mkdir(parents=True,exist_ok=True)
ua={'User-Agent':'CroissantPlanckVideo/1.0 (single asset download; Powered by Poly Haven)'}
def get(url):
    for attempt in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url,headers=ua),timeout=75) as f:return f.read()
        except Exception:
            if attempt==2:raise
            time.sleep(2**attempt)
data=json.loads(get('https://api.polyhaven.com/files/yellow_onion'))
item=data['gltf']['2k']['gltf']
url=item['url']
def save(name,data):
    p=(root/name).resolve()
    assert p.is_relative_to(root.resolve()),name
    p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
    return hashlib.sha256(data).hexdigest()
raw=get(url)
manifest={'source':'https://polyhaven.com/a/yellow_onion','license':'CC0','credit':'Poly Haven / Kuutti Siitonen','files':{}}
manifest['files']['onion.gltf']=save('onion.gltf',raw)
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

import pathlib,json,urllib.request,hashlib
url='https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/cid/441491/record/JSON?record_type=3d'
with urllib.request.urlopen(url,timeout=90) as f: raw=f.read()
c=json.loads(raw)['PC_Compounds'][0]
a=c['atoms'];ids=a['aid'];els=a['element'];p=c['coords'][0]['conformers'][0];coordids=c['coords'][0]['aid']
from collections import Counter
assert Counter(els)=={6:3,1:6,8:1,16:1}, Counter(els)
xyz={aid:[p['x'][i],p['y'][i],p['z'][i]] for i,aid in enumerate(coordids)}
assert set(ids)==set(coordids)
bond=c['bonds'];m={'cid':441491,'source':url,'sha256':hashlib.sha256(raw).hexdigest(),'atoms':[{'id':aid,'element':el,'xyz':xyz[aid]} for aid,el in zip(ids,els)],'bonds':list(zip(bond['aid1'],bond['aid2'],bond['order']))}
pathlib.Path('production/onion-v1/molecule.json').write_text(json.dumps(m))
print('Validated propanethial S-oxide:',Counter(els),len(m['bonds']),'bonds')
