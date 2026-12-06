"""Real Blender staging diagnostic for voice-locked episodes; not a character bake."""
import bpy, json, sys, math
from pathlib import Path
from mathutils import Vector
from measure_geometry import bounds

ep,cu,geo,out=sys.argv[sys.argv.index('--')+1:]
out=Path(out);out.mkdir(parents=True,exist_ok=True)
cue=json.loads(Path(cu).read_text());g=json.loads(Path(geo).read_text())
sc=bpy.context.scene;sc.frame_set(1);bpy.context.view_layer.update()
dep=bpy.context.evaluated_depsgraph_get()
def obj(n):return bpy.data.objects[n]
def box(o):return bounds(o,bpy.context.evaluated_depsgraph_get())
def xy(b):return (*b[0][:2],*b[1][:2])
def center(b):return Vector([(a+z)/2 for a,z in zip(*b)])
def shift(r,x,y):return (r[0]+x,r[1]+y,r[2]+x,r[3]+y)
def inside(r,q,m=.04):return r[0]+m<=q[0] and r[1]+m<=q[1] and r[2]-m>=q[2] and r[3]-m>=q[3]
def clear(a,b,m=.04):return a[2]+m<=b[0] or b[2]+m<=a[0] or a[3]+m<=b[1] or b[3]+m<=a[1]
def obstacles(exclude=()):
    names={'Table','ChairBack1','ChairBack2','ChairFront','Backpack','FridgeBody','Stove','Plinth','Carcass','Top','Door','Drawer','FridgeHandle'}
    return {o.name:xy(box(o)) for o in sc.objects if o.name not in exclude and o.name.split('.')[0] in names and (o.type=='MESH' or o.children_recursive)}
floor=xy(box(obj('Floor')))
for n in ('Table','Rug','ChairBack1','Mom_rig','Kid_rig'):
    now=box(obj(n));old=g['world_bounds_m'][n]
    if any(abs(a-b)>1e-4 for v,w in zip(now,old) for a,b in zip(v,w)):raise ValueError('Baseline mismatch: '+n)
report={'episode':ep,'status':'STAGING_DIAGNOSTIC_ONLY','frame_count':cue['frame_count'],'unverified':['actor animation','hand contact','foot contact','camera framing','visual QA']}
if ep=='02':
    rug,chair=obj('Rug'),obj('ChairBack1')
    if rug.parent or chair.parent:raise ValueError('Expected original root objects')
    rb,cb=box(rug),box(chair);r,c=xy(rb),xy(cb);rc,cc=center(rb),center(cb)
    obs=obstacles(('ChairBack1',));travel=max(f['travel_m'] for f in cue['frames'])
    report.update(room=floor,obstacles=obs,travel_m=travel)
    if not .25<=travel<=.261:raise ValueError('Unexpected travel')
    candidates=[]
    for axis in (0,1):
        for i in range(-20,21):
            for j in range(-23,16):
                p=Vector((i/10,j/10,0));dr=p-rc;dc=p-cc
                rr=shift(r,dr.x,dr.y);cr=shift(c,dc.x,dc.y)
                sweep=(rr[0],rr[1],rr[2]+(travel if axis==0 else 0),rr[3]+(travel if axis==1 else 0))
                if not inside(rr,cr) or not inside(floor,sweep) or not all(clear(sweep,o) for o in obs.values()):continue
                # Require room for both actor standing proxies outside opposite rug edges.
                actors=[]
                for sign,margin in ((1,.52),(-1,.30)):
                    q=p.copy();q[axis]=(rr[axis+2] if sign>0 else rr[axis])+sign*margin
                    rect=(q.x-.23,q.y-.23,q.x+.23,q.y+.23)
                    if not inside(floor,rect,.02) or not all(clear(rect,o,.02) for o in obs.values()):break
                    actors.append([q.x,q.y])
                if len(actors)==2:candidates.append((dr.length,axis,dr.copy(),dc.copy(),actors))
    if not candidates:
        (out/'staging.json').write_text(json.dumps({**report,'status':'NO_CLEAR_LAYOUT'},indent=2))
        raise RuntimeError('No clear unchanged rug layout with standing proxies')
    _,axis,dr,dc,actors=min(candidates,key=lambda x:x[0])
    rug.location+=Vector((dr.x,dr.y,0));chair.location+=Vector((dc.x,dc.y,rb[1][2]-cb[0][2]))
    bpy.context.view_layer.update()
    if abs(box(chair)[0][2]-box(rug)[1][2])>.001:raise RuntimeError('Chair height mismatch')
    d=Vector((1,0,0) if axis==0 else (0,1,0));r0=rug.location.copy();c0=chair.location.copy()
    sc.frame_end=cue['frame_count'];sc.render.fps=30
    bpy.context.preferences.edit.keyframe_new_interpolation_type='CONSTANT'
    for row in cue['frames']:
        f=row['frame'];delta=d*row['travel_m']
        for o,rest in ((rug,r0),(chair,c0)):
            o.location=rest+delta;o.keyframe_insert('location',frame=f)
    for row in cue['frames']:
        sc.frame_set(row['frame'])
        if ((rug.location-r0)-(chair.location-c0)).length>1e-5:raise RuntimeError('Chair/rug slip')
    report.update(status='PROP_BAKE_PASS_ACTORS_PENDING',axis=axis,standing_proxies=actors,rug_bounds=box(rug),chair_bounds=box(chair))
    sc.frame_set(1);bpy.ops.wm.save_as_mainfile(filepath=str(out/'props.blend'))
elif ep=='01':
    tab=box(obj('Table'));kid=box(obj('Kid_rig'));chair=box(obj('ChairFront'))
    z=[r[2] for r in g['table_underside_samples'] if r[2] is not None]
    if not z:raise RuntimeError('No table ray hits')
    # Grid values are ray intersections, not collision-tested crawl paths.
    report.update(table_bounds=tab,kid_rest_bounds=kid,chair_bounds=chair,underside_ray_min=min(z),underside_ray_max=max(z),spoon_bounds=box(obj('P_wooden_spoon')),fridge_bounds=box(obj('FridgeBody')),obstacles=obstacles(),status='MEASURED_CRAWL_AND_SEAT_BAKE_PENDING')
else:raise ValueError(ep)
(out/'staging.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report))
