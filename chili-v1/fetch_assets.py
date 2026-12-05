import pathlib,json,urllib.request,hashlib
url='https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/cid/1548943/record/JSON?record_type=3d'
with urllib.request.urlopen(url,timeout=90) as f: raw=f.read()
c=json.loads(raw)['PC_Compounds'][0]
a=c['atoms'];ids=a['aid'];els=a['element'];p=c['coords'][0]['conformers'][0];coordids=c['coords'][0]['aid']
from collections import Counter
assert Counter(els)=={6:18,1:27,7:1,8:3}, Counter(els)
xyz={aid:[p['x'][i],p['y'][i],p['z'][i]] for i,aid in enumerate(coordids)}
assert set(ids)==set(coordids)
bond=c['bonds'];m={'cid':1548943,'source':url,'sha256':hashlib.sha256(raw).hexdigest(),'atoms':[{'id':aid,'element':el,'xyz':xyz[aid]} for aid,el in zip(ids,els)],'bonds':list(zip(bond['aid1'],bond['aid2'],bond['order']))}
pathlib.Path('production/chili-v1/molecule.json').write_text(json.dumps(m))
print('Validated capsaicin:',Counter(els),len(m['bonds']),'bonds')

# Use the publicly offered CC0 download from an independent provider.
url='https://grab3d.com/dl/chili-pepper/chili-pepper.glb'
with urllib.request.urlopen(url,timeout=90) as f: raw=f.read()
assert raw[:4]==b'glTF' and len(raw)>100000, 'Invalid downloaded GLB'
root=pathlib.Path('production/chili-v1');(root/'pepper.glb').write_bytes(raw)
(root/'source.json').write_text(json.dumps({'asset':'https://grab3d.com/models/food/chili-pepper/','license':'CC0','url':url,'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw),'selection':'isolate single pepper from three-pepper source'},indent=2))
assert all(a in ids and b in ids for a,b,_ in m['bonds'])
