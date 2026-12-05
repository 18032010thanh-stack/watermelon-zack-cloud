import pathlib,json,urllib.request,hashlib
url='https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/cid/5988/record/JSON?record_type=3d'
with urllib.request.urlopen(url,timeout=90) as f: raw=f.read()
c=json.loads(raw)['PC_Compounds'][0]
a=c['atoms'];ids=a['aid'];els=a['element'];p=c['coords'][0]['conformers'][0];coordids=c['coords'][0]['aid']
from collections import Counter
assert Counter(els)=={6:12,1:22,8:11}, Counter(els)
xyz={aid:[p['x'][i],p['y'][i],p['z'][i]] for i,aid in enumerate(coordids)}
assert set(ids)==set(coordids)
bond=c['bonds'];m={'cid':5988,'source':url,'sha256':hashlib.sha256(raw).hexdigest(),'atoms':[{'id':aid,'element':el,'xyz':xyz[aid]} for aid,el in zip(ids,els)],'bonds':list(zip(bond['aid1'],bond['aid2'],bond['order']))}
pathlib.Path('production/candy-v1/molecule.json').write_text(json.dumps(m))
print('Validated sucrose:',Counter(els),len(m['bonds']),'bonds')
