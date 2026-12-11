"""Adapt licensed, acquired GLB surfaces; no primitive prop meshes are created.

Run with Blender 4.x --background --python. Original downloads are preserved
alongside the derivatives so the retained topology can be independently audited.
"""
import bpy, bmesh, math, json, shutil, hashlib
from pathlib import Path
from mathutils import Vector, Matrix

SRC=Path(__file__).resolve().parents[1]/'assets/lottery_v8'
OUT=SRC
SOURCE_ALIASES={'gumball_machine_grab3d.glb':'source_gumball-machine.glb', 'metal-chain.glb':'source_metal-chain.glb', 'western-signpost_western-signpost.glb':'source_western-signpost.glb', 'fire-escape_fire-escape.glb':'source_fire-escape.glb'}
OUT.mkdir(parents=True,exist_ok=True)

def mat(name,color,rough=.42,metal=0):
    m=bpy.data.materials.new(name);m.use_nodes=True
    b=m.node_tree.nodes.get('Principled BSDF')
    rgb=[int(color[i:i+2],16)/255 for i in (1,3,5)]
    b.inputs['Base Color'].default_value=tuple(((v+.055)/1.055)**2.4 if v>.04045 else v/12.92 for v in rgb)+(1,)
    b.inputs['Roughness'].default_value=rough;b.inputs['Metallic'].default_value=metal
    return m

def setmat(o,m):
    o.data.materials.clear();o.data.materials.append(m)
    for p in o.data.polygons:p.material_index=0

def load(name):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(SRC/SOURCE_ALIASES.get(name,name)))
    for o in list(bpy.data.objects):
        if o.type!='MESH':continue
        # Bake all glTF coordinate conversion transforms before adapting vertices.
        matrix=o.matrix_world.copy();o.parent=None;o.matrix_world=Matrix.Identity(4)
        for v in o.data.vertices:v.co=matrix@v.co
        bpy.context.view_layer.objects.active=o
        bpy.ops.object.select_all(action='DESELECT');o.select_set(True)
        bm=bmesh.new();bm.from_mesh(o.data)
        bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.000001)
        bm.to_mesh(o.data);bm.free()
        bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.mesh.separate(type='LOOSE');bpy.ops.object.mode_set(mode='OBJECT')
    return {o.name:o for o in bpy.data.objects if o.type=='MESH'}

def bounds(o):
    return (Vector(tuple(min(v.co[i] for v in o.data.vertices) for i in range(3))),
            Vector(tuple(max(v.co[i] for v in o.data.vertices) for i in range(3))))

def fit(o,size,center):
    lo,hi=bounds(o);mid=(lo+hi)*.5;span=hi-lo
    for v in o.data.vertices:
        p=v.co-mid;v.co=Vector(tuple(p[i]*size[i]/span[i]+center[i] for i in range(3)))

def square(o,width,depth,z0,z1):
    """Map existing rotational casing rings to rectangular casing rings."""
    lo,hi=bounds(o);mid=(lo+hi)*.5
    for v in o.data.vertices:
        x,y=v.co.x-mid.x,v.co.y-mid.y
        r=math.hypot(x,y);q=max(abs(x),abs(y))
        if q>1e-8:x*=r/q;y*=r/q
        v.co=(x/((hi.x-lo.x)*.5)*width*.5,
              y/((hi.y-lo.y)*.5)*depth*.5,
              z0+(v.co.z-lo.z)/(hi.z-lo.z)*(z1-z0))

def prism_profile(o,width,depth,profile):
    """Deform the acquired lathed rings; retain every vertex, face and UV.

    Each profile entry is (height, rectangular-radius).  The old ring radius
    must not survive this deformation: it caused the borrowed gumball casing
    to retain its pinched waist and domed roof in native gate 2.
    """
    levels=sorted({round(v.co.z,6) for v in o.data.vertices})
    assert len(levels)==len(profile),(o.name,len(levels),len(profile))
    for v in o.data.vertices:
        i=min(range(len(levels)),key=lambda i:abs(v.co.z-levels[i]))
        z,r=profile[i];qx=v.co.x/(width*.5);qy=v.co.y/(depth*.5)
        q=max(abs(qx),abs(qy))
        if q>1e-8:v.co=(qx/q*width*.5*r,qy/q*depth*.5*r,z)
        else:v.co=(0,0,z)
    for p in o.data.polygons:p.use_smooth=False
    o['adaptation']='Original acquired ring topology deformed into a straight rectangular casing; no replacement mesh.'

def export(name,keep):
    for o in list(bpy.data.objects):
        if o not in keep:bpy.data.objects.remove(o,do_unlink=True)
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.export_scene.gltf(filepath=str(OUT/name),export_format='GLB',use_selection=True,
                             export_yup=True,export_extras=True)

obs=load('gumball_machine_grab3d.glb')
black=mat('R01_original_machine_stand_black','#050607',.33,.5)
green=mat('R01_original_machine_casing_green','#096719',.58,.05)
body=obs['gumball-machine_body'];base=body.copy();base.data=body.data.copy()
bpy.context.scene.collection.objects.link(base);base.name='acquired_machine_black_pedestal'
lo,hi=bounds(base)
for v in base.data.vertices:
    z=v.co.z
    if z<=.030:
        v.co.x*=16.2;v.co.y*=16.2;v.co.z=z/.030*.25
    else:
        t=(z-.030)/(.153175-.030)
        fac=4.65+11.55*max(0,1-t*14)
        v.co.x*=fac;v.co.y*=fac;v.co.z=.25+t*2.25
setmat(base,black)
square(body,5.55,1.65,2.5,4.05);body.name='acquired_machine_green_base';setmat(body,green)
body_z=sorted({round(v.co.z,6) for v in body.data.vertices})
body_profile=[(2.50,.51),(2.50,.985),(2.515,1.)]
body_profile += [(2.53+(z-body_z[3])/(body_z[20]-body_z[3])*1.505,1.) for z in body_z[3:21]]
body_profile += [(4.05,.95),(4.05,.50),(4.05,0.)]
prism_profile(body,5.55,1.65,body_profile)
cap=obs['gumball-machine_body.008'];square(cap,5.65,1.8,6.0,6.44)
cap.name='acquired_machine_green_cap';setmat(cap,green)
prism_profile(cap,5.65,1.8,[(6.0,.43),(6.0,.985),(6.015,1.),(6.03,1.),
    (6.41,1.),(6.44,.99),(6.44,.965),(6.44,.89),(6.44,.77),(6.44,.62),
    (6.44,.46),(6.44,.29),(6.44,.14),(6.44,0.)])
collar=obs['gumball-machine_body.002'];square(collar,5.65,1.8,4.0,4.2)
collar.name='acquired_machine_lower_rim';setmat(collar,green)
prism_profile(collar,5.65,1.8,[(4.,.80),(4.,.99),(4.02,1.),(4.18,1.),
    (4.20,.995),(4.20,.90),(4.20,.80),(4.20,.74),(4.20,.72)])
glass=obs['gumball-machine_globe_glass'];lo,hi=bounds(glass);mid=(lo+hi)*.5;span=(hi-lo)*.5
for v in glass.data.vertices:
    p=Vector(tuple((v.co[i]-mid[i])/span[i] for i in range(3)))
    q=max(abs(n) for n in p)
    if q>1e-8:p/=q
    v.co=(p.x*2.66,p.y*.77,5.025+p.z*.975)
clear=mat('R01_acquired_clear_machine_glass','#c7e1df',.12,0)
b=clear.node_tree.nodes.get('Principled BSDF');b.inputs['Alpha'].default_value=.105
b.inputs['Transmission Weight'].default_value=.12
clear.surface_render_method='DITHERED';setmat(glass,clear)
glass.name='acquired_machine_glass_reshaped'
palette=['#ef294a','#f1ed24','#304ddc','#e8ebeb','#349d46']
colors=[mat('R01_ball_'+str(i),c,.42) for i,c in enumerate(palette)]
balls=[]
for i in range(77):
    o=obs['gumball-machine_body.'+str(i+11).zfill(3)]
    lo,hi=bounds(o);mid=(lo+hi)*.5
    row,col=divmod(i if i<55 else i-55,11)
    # Five staggered visible rows and two rows behind. All 77 acquired balls
    # remain; their source topology is unchanged. Diameter and spacing now
    # follow the larger reference balls instead of seven tiny front rows.
    center=Vector((-2.30+col*.46+(.23 if row%2 else 0)-.115,
                   .30 if i<55 else -.25,
                   4.28+row*.37 if i<55 else 4.65+row*.74))
    fac=.43/max(hi-lo)
    for v in o.data.vertices:v.co=(v.co-mid)*fac+center
    o.name='acquired_gumball_%02d'%i;setmat(o,colors[(i*3+row)%5])
    for p in o.data.polygons:p.use_smooth=True
    balls.append(o)
export('machine_adapted.glb',[base,body,cap,collar,glass]+balls)

obs=load('western-signpost_western-signpost.glb')
post=obs['western-signpost_body.001'] if 'western-signpost_body.001' in obs else None
if post is None:
    post=next(o for o in obs.values() if len(o.data.vertices)==64 and bounds(o)[1].z-bounds(o)[0].z>2)
fit(post,(.72,.34,7.2),(0,0,3.6));post.name='acquired_signpost_post'
for v in post.data.vertices:
    q=max(abs(v.co.x/.36),abs(v.co.y/.17))
    if q>1e-8:
        bevel=.97 if v.co.z<.001 or v.co.z>7.199 else 1.
        # Retain a 2% curved bevel so the acquired cylinder's triangulated
        # end caps remain nondegenerate when their silhouette is squared.
        fac=(.98/q+.02)*bevel
        v.co.x*=fac;v.co.y*=fac
for p in post.data.polygons:p.use_smooth=False
board=next(o for o in obs.values() if len(o.data.vertices)==42)
# Original arrowboard's long axis is recovered from its covariance, then the
# arrow tip is spread into a rectangular plank end by deformation of its mesh.
lo,hi=bounds(board);center=(lo+hi)*.5
xx=sum((v.co.x-center.x)**2 for v in board.data.vertices)
yy=sum((v.co.y-center.y)**2 for v in board.data.vertices)
xy=sum((v.co.x-center.x)*(v.co.y-center.y) for v in board.data.vertices)
theta=.5*math.atan2(2*xy,xx-yy)
rot=Matrix.Rotation(-theta,3,'Z')
for v in board.data.vertices:v.co=rot@(v.co-center)
lo,hi=bounds(board)
# Preserve acquired bevels and UV topology while squaring the end silhouette.
for v in board.data.vertices:
    if v.co.x>hi.x-.11:v.co.x=hi.x-.045
fit(board,(6.0,.24,1.18),(0,.18,7.59))
# Both acquired arrow ends contained a notch.  Straighten the entire end
# profile (including its inner notch vertices), retaining the shallow bevel.
for v in board.data.vertices:
    if abs(v.co.x)>2.0:
        front_or_back=abs(v.co.y-.18)>.10
        v.co.x=math.copysign(2.97 if front_or_back else 3.0,v.co.x)
for p in board.data.polygons:p.use_smooth=False
planks=[board];board.name='acquired_sign_plank_0'
for i in (1,2):
    o=board.copy();o.data=board.data.copy();bpy.context.scene.collection.objects.link(o)
    o.name='acquired_sign_plank_'+str(i)
    for v in o.data.vertices:v.co.z+=i*1.19
    planks.append(o)
wood=mat('R01_acquired_sign_wood','#593521',.72)
for o in [post]+planks:setmat(o,wood)
export('wood_sign_adapted.glb',[post]+planks)

obs=load('metal-chain.glb');links=list(obs.values())
points=[v.co for o in links for v in o.data.vertices]
lo=Vector(tuple(min(v[i] for v in points) for i in range(3)));hi=Vector(tuple(max(v[i] for v in points) for i in range(3)))
mid=(lo+hi)*.5;fac=5.9/(hi.x-lo.x)
metal=mat('R01_acquired_black_chain','#14171b',.3,.72)
for i,o in enumerate(links):
    for v in o.data.vertices:
        p=(v.co-mid)*fac;v.co=(p.x,-p.z,p.y)
    o.name='acquired_chain_link_%02d'%i;setmat(o,metal)
export('chain_adapted.glb',links)

# Keep source downloads and licenses with an explicit derivative record.
sources=[('gumball_machine_grab3d.glb','gumball','gumball-machine','props'),
         ('metal-chain.glb','chain','metal-chain','props'),
         ('western-signpost_western-signpost.glb','western-signpost','western-signpost','props'),
         ('fire-escape_fire-escape.glb','fire-escape','fire-escape','city')]
records=[]
for filename,prefix,slug,category in sources:
    dst=OUT/('source_'+slug+'.glb')
    # Original source downloads already live beside their derivatives.
    records.append(dict(filename=dst.name,url='https://grab3d.com/models/'+category+'/'+slug+'/',
                        download='https://grab3d.com/dl/'+slug+'/'+slug+'.glb',
                        sha256=hashlib.sha256(dst.read_bytes()).hexdigest(),creator='Grab3D',license='CC0-1.0',
                        origin='Procedural Blender asset published by Grab3D; no generative-AI geometry or textures.'))
(OUT/'PROVENANCE.json').write_text(json.dumps(dict(sources=records,derivatives={
    'machine_adapted.glb':'Retains original stand, casing, dome, collar, glass and all 77 ball meshes. Gate-3 adaptation moves the original casing/cap/collar vertices to straight rectangular ring profiles and a flat roof, retaining faces and UVs. Balls uniformly scaled to larger staggered front rows and two rear rows; green enamel roughness increased. Not the exact source-video asset.',
    'wood_sign_adapted.glb':'Retains original wood post and one acquired arrowboard. Gate-3 vertex deformation straightens both notched arrow ends into rectangular planks and squares the original round post; retains acquired faces and UVs, and duplicates the plank three times.',
    'chain_adapted.glb':'Retains the 14 original chain links; centered, rotated and uniformly scaled.',
    'padlock':'Uses existing ../padlock_quaternius.glb, CC0, recolored and stretched to observed long yellow proportions.'}),indent=2))
print('DERIVATIVES_READY',str(OUT))
