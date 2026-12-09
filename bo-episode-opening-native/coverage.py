"""Fill previously missing story lines. Native town and existing props only.
Diagnostic samples; no final timing or script text stored in public CI.
"""
import sys,pathlib,math,os
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
from adaptation import *
from incident import giant,shadow,held,visible,look_at,readable_camera
from interaction_pose import compact_sit
import jump
def fill(role,base,half,lines):
    x,y,z=choose(base,half);S=anim.Scene(ep+"_"+role,duration=4);rigs={}
    def person(n,av,dx,dy,yaw=0):
        a,r=cast(S,n,av,x+dx,y+dy,yaw);rigs[n]=r;return a,r
    def p(k,dx,dy,dz=0,yaw=0):return prop(k,x+dx,y+dy,z+dz,yaw)
    focus=(x,y,z+3);offset=(9,16,6);frames=[12,72]
    if role=="escape":
        n,nr=person("neighbor","red",0,0);a,r=person("jax","jax",-7,-4)
        b=p("bo_open_bin",0,0);lid=p("bo_bin_lid",0,2,5.55);lid.rotation_euler.x=math.radians(-75)
        jump.jump(n,.35,dx=0,dy=-4,height=4.5,scene=S)
        walk.walk(n,1.4,x+6,y-9,scene=S,gait="run")
        act.point(a,.4,at_xy=(x,y-4))
        def update(f):
            if f<10:nr["root"].location.z+=.3
        focus=(x+1,y-3,z+3);offset=(10,-17,7);frames=[10,27,72]
    elif role=="van_pickup":
        a,r=person("jax","jax",7,-6,-90);d,dr=person("dad","dad",3,9,180);v,vr=person("seller","ben",8,5,90)
        van=p("bo_ice_van",0,0)
        act.point(d,.15,at_xy=(x,y));act.point(v,.3,at_xy=(x,y+4))
        walk.walk(a,.1,x+6,y+3,scene=S,gait="run")
        jump.jump(a,1.45,dx=-3.55,dy=.55,height=3,scene=S)
        key=kit("borrow_key",x,y,z);key.torus(.22,.06,(0,0,0),"#c6cad0");key.box((.1,.5,.08),(0,.4,0),"#c6cad0")
        def update(f):
            held(vr if f<31 else dr,key.root,(0,0,0))
            if f>=58:
                r["root"].location=(x+2.45,y+3.55,z+2.8)
                dr["root"].location=(x-2.45,y+3.55,z+2.8)
                for rr in (r,dr):
                    rr["joints"]["Left Leg"].rotation_euler.x=math.radians(85)
                    rr["joints"]["Right Leg"].rotation_euler.x=math.radians(85)
        # Include the roof loudspeakers as an insert, then handover and entry.
        frames=[10,34,65];focus=(x+4,y+2,z+5.5);offset=(18,19,8)
    elif role=="windows":
        # Interior / side-angle shot: camera and observer share the same side
        # of the actual native pane. Do not render through an opaque facade.
        # Select the camera by three geometric sightlines, not by object name alone.
        dg=bpy.context.evaluated_depsgraph_get()
        matches=[]
        for ob in native:
            if ob.type!="MESH" or not any(k in ob.name.lower() for k in ("window","glass","pane")):continue
            if any(k in ob.name.lower() for k in ("lantern","car","bus","door","bulb")):continue
            corners=[ob.matrix_world@Vector(v) for v in ob.bound_box]
            lo=Vector(tuple(min(v[i] for v in corners) for i in range(3)));hi=Vector(tuple(max(v[i] for v in corners) for i in range(3)))
            c=(lo+hi)/2;dim=hi-lo;axis=0 if dim.x<dim.y else 1
            if not (3<c.z<22 and 2.1<dim.z<12 and 2.1<max(dim.x,dim.y)<18 and min(dim.x,dim.y)<1.8):continue
            dist=(Vector((x,y,6))-c).length
            matches.append((dist,ob,c,dim,axis))
        def clear(a,b,ignore_window=None):
            delta=b-a
            if delta.length<.05:return False
            ok,p,n,idx,o,m=sc.ray_cast(dg,a,delta.normalized(),distance=max(.01,delta.length-.25))
            return not ok or (ignore_window is not None and o.original==ignore_window and (p-b).length<.55)
        candidates=[]
        for _,ob,c,dim,axis in sorted(matches,key=lambda q:q[0])[:180]:
            normal=Vector((1,0,0) if axis==0 else (0,1,0));side=Vector((-normal.y,normal.x,0))
            for sign in (-1,1):
                toward=normal*sign
                for distance in (1.8,2.5,3.3):
                    # A plausible foot support is essential; no hovering in midair.
                    base=c+toward*distance
                    ok,floor,n,idx,ground_ob,m=sc.ray_cast(dg,base+Vector((0,0,.1)),(0,0,-1),distance=5.0)
                    if not ok or n.z<.82 or not 2.2<c.z-floor.z<4.9:continue
                    foot=Vector((base.x,base.y,floor.z))
                    head=foot+Vector((0,0,4.4));torso=foot+Vector((0,0,2.8))
                    if not clear(head,c,ob) or not clear(torso,foot+Vector((0,0,.4))):continue
                    for lateral in (-1,1):
                        # Side / back three-quarter so face and window both read.
                        eye=foot+toward*2.7+side*lateral*8+Vector((0,0,4.8))
                        if not clear(eye,head) or not clear(eye,torso) or not clear(eye,c,ob):continue
                        look=(head+torso+c)/3
                        candidates.append((_,ob,foot,toward,look,eye))
            if len(candidates)>=3:break
        if not candidates:raise ValueError("No verified native window + supported observer + camera; retain HOLD, do not fake scene")
        _,ob,foot,toward,look,eye=candidates[0]
        yaw=math.degrees(math.atan2(toward.x,-toward.y))
        a,r=cast(S,"observer","kai",foot.x,foot.y,yaw);rigs["observer"]=r
        act.look(a,.15,turn=12,nod=-8,dur=.35)
        act.shock(a,1.0)
        z=foot.z;focus=tuple(look);offset=tuple(eye-look)
        light("observer fill","AREA",tuple(eye+Vector((0,0,2))),tuple(foot+Vector((0,0,3))),900,size=5)
        (out/"WINDOW_SELECTION.json").write_text(json.dumps(dict(window=ob.name,foot=list(foot),camera=list(eye),candidate_count=len(candidates),source_geometry_changed=False),indent=2))
        def update(f):pass
        frames=[20,60]
    elif role=="shopping":
        a,r=person("jax","jax",-2,-4,0);d,dr=person("dad","dad",2,-4,0)
        k=kit("market_table",x,y+2,z);table(k)
        basket=p("bo_bread_basket",0,2,3.14);v,vr=person("vendor","ben",0,5,180)
        walk.walk(a,.25,x-2,y-.5,scene=S,gait="walk");walk.walk(d,.4,x+2,y-.5,scene=S,gait="walk")
        act.point(d,1.45,at_xy=(x,y+2));act.wave(v,1.5,n=1)
        def update(f):pass
        frames=[15,65];focus=(x,y,z+3.3);offset=(9,-15,5)
    elif role=="hat_chase":
        n,nr=person("neighbor","red",0,-4);sh,sr=person("shadow","red",0,-8);shadow(sr)
        a,r=person("jax","jax",-5,-3);d,dr=person("dad","dad",-8,-3)
        lamp=hat(nr,"bo_four_lamp_hat",.5062100172);small_props.set_lamps(lamp,False,energy=0)
        walk.walk(n,.2,x+5,y+4,scene=S,gait="run");walk.walk(sh,.45,x+3,y+3,scene=S,gait="run")
        act.point(a,1.1,at_xy=(x+6,y+5));walk.walk(a,1.4,x+6,y+5,scene=S,gait="run");walk.walk(d,1.6,x+3,y+5,scene=S,gait="run")
        def update(f):sr["root"].scale=(1.75,1.75,1.9)
        frames=[10,39,84];focus=(x,y,z+4);offset=(15,17,8)
    elif role=="parking_run":
        a,r=person("jax","jax",-3,-4);d,dr=person("dad","dad",-6,-4);n,nr=person("neighbor","red",1,-7)
        sh,sr=person("shadow","red",1,-12);shadow(sr)
        lamp=hat(nr,"bo_four_lamp_hat",.5062100172);small_props.set_lamps(lamp,False,energy=0)
        p("bo_ice_van",-12,1);p("bo_cargo_truck",12,4)
        for actor,dx,dy in [(a,-3,8),(d,-6,7),(n,1,5),(sh,1,0)]:
            walk.walk(actor,.2,x+dx,y+dy,scene=S,gait="run")
        def update(f):sr["root"].scale=(1.6,1.6,1.8)
        frames=[16,76];focus=(x-1,y,z+3.5);offset=(13,18,7)
    elif role=="court_arrival":
        a,r=person("jax","jax",-3,-6);n,nr=person("neighbor","red",0,-10)
        sh,sr=person("shadow","red",0,-15);shadow(sr)
        k=kit("court_marker",x,y+4,z);k.box((28,20,.08),(0,0,.04),"#658f91")
        for dx in (-14,0,14):k.box((.12,20,.03),(dx,0,.09),"#f6f3df")
        for dx in (-12,12):
            k.box((.35,.35,8),(dx,0,4),"#414b56");k.box((.25,3.4,2),(dx,0,7.8),"#f6f3df")
        for actor,dx,dy in [(a,-3,4),(n,0,1),(sh,0,-3)]:walk.walk(actor,.2,x+dx,y+dy,scene=S,gait="run")
        def update(f):sr["root"].scale=(1.6,1.6,1.8)
        frames=[15,70];focus=(x,y,z+4);offset=(14,23,9)
    elif role=="street_rescue":
        m,mr=person("mechanic","ben",-2.45,3.55);a,r=person("resident","kai",0,14,180)
        sh,sr=person("shadow","kai",0,17,180);shadow(sr)
        v=p("bo_rescue_truck",0,0)
        compact_sit(m,.05,dict(h=2.8,x=x-2.45,y=y+3.55,yaw=0),scene=S)
        beams=[light("rescue beam","SPOT",(x+dx,y+9.4,z+3),(x,y+14,z+2.5),0,(1,.91,.73)) for dx in (-3.5,3.5)]
        act.shock(a,.3)
        def update(f):
            u=max(0,min(1,(f-24)/32))
            for beam in beams:beam.data.energy=65000 if f>=24 else 0
            sr["root"].location=sr["root"].location.lerp(r["root"].location,u);sr["root"].scale=(1-.95*u,1-.95*u,max(.015,1-u));visible(sr["root"],u<1)
        frames=[16,40,76];focus=(x,y+9,z+4);offset=(15,20,9)
    elif role=="power_restore":
        a,r=person("worker","ben",-2,-2,0);b,br=person("worker2","dad",2,-2,0)
        k=kit("cabinet",x,y,z);k.box((2.5,1.7,3.5),(0,0,1.75),"#697782")
        door=k.box((2.3,.12,3.2),(0,-.92,1.75),"#50616f")
        panel=k.box((.7,.12,.5),(0,-1.01,2.5),"#e2be57",emit=0)
        a.move(.4,.55,{"rarm.swing":80,"rarm.raise":15},ease="smooth")
        act.point(b,1.5,at_xy=(x,y))
        bulbs=[light("restored street light","SPOT",(x+dx,y+3,z+15),(x+dx,y,z+1),0,(1,.83,.58)) for dx in (-8,0,8)]
        def update(f):
            for bulb in bulbs:bulb.data.energy=17000 if f>=48 else 0
            show_lamp(panel,f>=48)
        frames=[15,65];focus=(x,y,z+3);offset=(9,-14,6)
    else:raise ValueError(role)
    data=S.bake(24)
    light("fill scene","AREA",(x+9,y+8,z+11),(x,y,z+3),1500,size=10)
    for f in frames:
        for name,r in rigs.items():pose(r,data["frames"][f-1]["actors"][name],z)
        update(f);bpy.context.view_layer.update()
        pts=[r["parts"]["Head"].matrix_world.translation.copy() for n,r in rigs.items() if "shadow" not in n]
        off=Vector(offset) if role=="windows" else readable_camera(focus,offset,pts)
        if role=="van_pickup" and f==10:
            target=(x,y-2.7,z+8.6);off=Vector((9,10,4))
        else:target=focus
        name=role+"_"+str(f).zfill(3)
        rows.append(dict(role=role,lines=lines,frame=f,file=name+".png",center=[x,y,z],seconds=render(name,target,off,f),status="VISUAL_QA_PENDING"))
roles=[
 ("escape",(285,-433),(12,10),[18]),
 ("van_pickup",(420,-470),(13,13),[22,23,24]),
 ("windows",(312.7,-198.7),(3,3),[26])
] if ep=="EP01" else [
 ("shopping",(455,27),(8,7),[9]),
 ("hat_chase",(312.7,-198.7),(7,8),[18,19]),
 ("parking_run",(420,-470),(13,13),[20]),
 ("court_arrival",(350,48),(18,15),[24]),
 ("street_rescue",(600,-322.5),(12,20),[29]),
 ("power_restore",(835,-253),(8,7),[30])
]
if os.environ.get("BO_WINDOW_ONLY")=="1":roles=[q for q in roles if q[0]=="windows"]
for role,base,half,lines in roles:
    try:fill(role,base,half,lines)
    except Exception as e:
        import traceback;traceback.print_exc();rows.append(dict(role=role,lines=lines,status="HOLD",error=str(e)))
    finally:
        for ob in list(bpy.data.objects):
            if ob not in keep:bpy.data.objects.remove(ob,do_unlink=True)
        bpy.context.view_layer.update()
        (out/"COVERAGE_QA.json").write_text(json.dumps(dict(episode=ep,samples=rows,timing="diagnostic only"),indent=2))
assert native.issubset(set(bpy.data.objects))
print("COVERAGE RESULTS:",json.dumps(rows))
