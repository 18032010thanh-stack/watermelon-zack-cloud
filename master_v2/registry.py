"""Small, deterministic restoration index. Archive no third-party meshes."""
from pathlib import Path
import sys,os,json,hashlib
here=Path(__file__).resolve().parent
root=here.parent;sys.path.insert(0,str(root/'rewind'))
from plan import shots,cast,write,sha,fx
author=Path(os.environ.get('R01_AUTHOR_ROOT',root/'author')).resolve()
def digest(p):
 if p.is_file():return sha(p)
 files=sorted(f for f in p.rglob('*') if f.is_file() and '__pycache__' not in f.parts)
 assert files,p
 return hashlib.sha256(''.join(f.relative_to(p).as_posix()+' '+sha(f)+'\n' for f in files).encode()).hexdigest()
def matches(f):return [s['id'] for s in shots if f(s)]
pin='709befbdfc002d8065014fffa1e86fe174f5b930'
src='https://github.com/CocajolaOffical/town-story-engine/tree/'+pin
rights='Roblox creator/platform terms. Distribution clearance not recorded.'
roles={
'hero':['#ebc766','BuzzCutBase tinted black','navy striped sailor shirt, piped collar, red scarf; left wrist device only during story','r01_sets.style_actor'],
'friend':['#eac974','native cap tinted green','red with short sleeve, navy legs','repair_exterior_sets.style_pupil'],
'kid':['#eac974','ben blonde hair fitted .78x/.88y','brown and cream stripes, blue trousers','repair_exterior_sets.style_pupil'],
'next':['#7d3816','kai fitted .84x/.92y','denim, white inset','repair_exterior_sets.style_pupil'],
'keeper':['#eac974','bald, brown moustache','green apron top, dark trousers','repair_exterior_sets.style_shopkeeper'],
'old':['#f1e5ce','Homemade_Meal 5163620561, silver .86','original leader suit','repair_exterior_sets.style_leader_details'],
'teacher':['#eac974','high bun and original round glasses','blue blouse and long sleeves','full_sets.style_actor']}
items=[]
def add(id,path,license,source,use,method='reused',setup='native',origin=False):
 p=(author if origin else root)/path
 assert p.exists()
 items.append(dict(id=id,path=('author/' if origin else '')+path,sha256=digest(p),license=license,source=source,status=method,setup=setup,planned=use))
reg={}
for name,(role,av,label) in cast.items():
 skin,hair,outfit,style=roles[name];path='assets/avatars_classic/'+av
 reg[name]=dict(label=label,source_role=role,avatar=av,rig='R6',scale=.79 if name=='kid' else 1,nominal_height_studs=3.95 if name=='kid' else 5,skin=skin,hair=hair,costume=outfit,style='r01_newspaper/scene/'+style.replace('.','.py::'),sockets={'hands':'part local (0,0,-1)','dial':'hero only / Left Arm (0,.52,-.51), -90 X'},face='assets/generated/faces via full_story.FACE_FILE_FOR_MEANING, UV lip overlay in adapter.py')
 if not any(x['id']=='avatar/'+av for x in items):add('avatar/'+av,path,rights,src+'/'+path,matches(lambda q:any(cast[n][1]==av for n in q['cast'])),origin=True)
write(here/'CAST_REGISTRY.json',reg)
add('faces','assets/generated/faces','Engine terms, check creator rights',src,matches(lambda q:True),'adapted','talk mask below UV .355, original eye area',True)
for id,filename,lic,credit,setup in [
 ('van','deliverytruck.glb','CC BY 3.0 • Poly by Google','R01_PROP_ASSET_CREDITS.md','6 studs high, animated base'),
 ('cup','teacup_google.glb','CC BY 3.0 • Poly by Google','INTERIOR_REPAIR_ASSET_CREDITS.md','0.65 high, warm ceramic, water surface'),
 ('book','book_quaternius.glb','CC0 • Quaternius','BOOK_TICKET_PAPERBOAT_CREDITS.md','1.3 x 1.7 x .16, desk base'),
 ('tickets','ticket_page_quaternius.glb','CC0 • Quaternius','BOOK_TICKET_PAPERBOAT_CREDITS.md','1.12 x .86 x .022 with foil'),
 ('backpack','backpack_jtoastie.glb','CC BY 3.0 • J-Toastie','BACKPACK_SOURCE_CREDIT.md','.8 uniform'),
 ('houses','town_house_quaternius.glb','Quaternius credit, primary license record pending','POOL_V7_DERIVATIVES.md','17.5–19.5 tall, alternate wall tints'),
 ('silver','hair_v8/white_combed_5163620561.json',rights,'hair_v8/PROVENANCE.json','.86 crown tint'),
 ('bun','hair_v8/high_bun_15611615047.json',rights,'hair_v8/high_bun_PROVENANCE.json','teacher role')]:
 add(id,'r01_newspaper/assets/'+filename,lic,'r01_newspaper/assets/'+credit,matches(lambda s:id in s['props'] or id=='houses' and s['set']=='street' or id=='silver' and 'old' in s['cast'] or id=='bun' and 'teacher' in s['cast']),'adapted',setup)
add('table','ep01_gravity/assets/table_creativetrio.glb','CC0 • CreativeTrio','ep01_gravity/assets/ATTRIBUTION.md',matches(lambda s:s['stage'] in ('market','shop')),'reused','3.15 top')
for mid,places in {'15077974482':['street'],'5003870763':['street'],'14874085291':['street'],'13060448511':['classroom'],'15077805709':['grocery','classroom'],'116789605263815':['classroom'],'10904552162':['grocery']}.items():
 model='assets/models/'+mid
 add(mid,model,rights,src+'/'+model,matches(lambda q:q['set'] in places),setup=json.loads((author/model/'model.json').read_text())['name'],origin=True)
for obj in ['coin','watch','shards','case','ball','cloth','water']:
 add(obj,'rewind/adapter.py','Original geometry for this production','Blender script',matches(lambda q:obj in q['props']),'new','see setup_props and update in adapter.py')
for n in sorted(set(x['id'] for x in fx)|{'amb_'+m for m in ('street','park','night','school_hall','house')}|{'step_'+m+'_'+str(i) for m in ['tile','concrete'] for i in range(4)}):
 add(n,'assets/sfx/'+n+'.wav','BigSoundBank royalty-free, no raw resale' if n.startswith(('amb_','bus_','bird_','whoosh_')) else 'CC0 • Kenney','author/assets/sfx/LICENSES.md',[x['shot'] for x in fx if x['id']==n],setup='direct cues plus automated bed/steps in mix.py',origin=True)
for n in ['full_story','full_sets','full_interior_sets','repair_exterior_sets','r01_sets','render_r01','lighting_v8','imported_props_v7']:
 add(n,'r01_newspaper/scene/'+n+'.py','Project baseline','r01_newspaper/production/RUNNER_INTERFACE.md',matches(lambda s:s['set'] in ['classroom','corridor'] if n=='full_interior_sets' else True),setup='pinned library, shot function selects components')
write(here/'ASSET_MANIFEST.json',dict(engine=src,repository='https://github.com/18032010thanh-stack/watermelon-zack-cloud/tree/206ecbfc1a7caf1821e4d5f085df0fd36835ade0',tree_lock='roblox_master_v2/r02_request.json',sound='rewind/audio_receipt.json',note='Direct inputs and known shared libraries. Planned references are not proof of visibility. Tree-level dependencies include further dressing and textures. Folder digest concatenates sorted relative path, space, hex SHA256, LF.',items=items))
print('verified inputs',len(items))
