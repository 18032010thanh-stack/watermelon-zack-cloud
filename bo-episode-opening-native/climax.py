"""Later story beats: diagnostic frames, not final continuous animation.
Uses existing frozen town, production wardrobe, poses and prop helpers.
"""
import sys,pathlib,math
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
from adaptation import *
from incident import giant,shadow,held,visible,look_at,readable_camera
import fall,jump
from interaction_pose import compact_sit
def stage_end(role,base,half):
    x,y,z=choose(base,half);S=anim.Scene(ep+"_"+role,duration=5.5);rigs={}
    def person(name,avatar,dx,dy,yaw=0):
        a,r=cast(S,name,avatar,x+dx,y+dy,yaw);rigs[name]=r;return a,r
    def p(kind,dx,dy,dz=0,yaw=0):return prop(kind,x+dx,y+dy,z+dz,yaw)
    focus=(x,y,z+3);offset=(10,18,6);frames=[12,58,116]
    if role=="alley":
        a,r=person("jax","jax",0,-4,0)
        walk.walk(a,.1,x,y+2,scene=S,gait="run")
        fall.trip_fall(a,1.7,scene=S)
        lid=p("bo_bin_lid",0,-4)
        g=giant(x,y-14,z);look_at(g,x,y)
        def update(f):
            t=(f-1)/24
            if t<1.7:held(r,lid,(0,0,.72))
            else:
                lid.location=(x+min(3,(t-1.7)*3),y+3+min(5,(t-1.7)*4),z+2.99);lid.rotation_euler=(math.pi/2,0,t*3)
                g.location.y=y-14+min(8,(t-1.7)*4)
                for arm in g.children:
                    if arm.name.startswith("gk_arm_"):arm.rotation_euler.x=math.radians(65)
        focus=(x,y,z+3.1);offset=(3,16,5);frames=[12,58,116]
    elif role=="ride":
        a,r=person("jax","jax",2.45,3.55);d,dr=person("dad","dad",-2.45,3.55)
        for actor,dx in ((a,2.45),(d,-2.45)):compact_sit(actor,.05,dict(h=2.8,x=x+dx,y=y+3.55,yaw=0),scene=S)
        van=p("bo_ice_van",0,0);g=giant(x,y-25,z)
        def update(f):
            t=(f-1)/24;travel=max(0,(t-.8)*4)
            van.location.y=y+travel
            for name in ("jax","dad"):rigs[name]["root"].location.y+=travel
            g.location.y=y-25+travel*.9
        frames=[24,64,116];focus=(x,y-3,z+9);offset=(32,38,13)
    elif role=="dawn":
        a,r=person("jax","jax",5,-4,0);d,dr=person("dad","dad",-5,-4,0)
        van=p("bo_ice_van",0,4);g=giant(x,y+28,z);look_at(g,x,y)
        # Existing tested vehicles stand in for community cars in this rough
        # composition ONLY. Do not certify the final passenger-car fleet.
        fleet=[p("bo_cargo_truck",dx,dy,0,yaw) for dx,dy,yaw in [(-23,-8,-30),(23,-8,30),(-24,14,-65),(24,14,65)]]
        smoke=kit("smoke_preview",x,y+28,z+6)
        for i in range(12):smoke.sphere(2.0+(i%3)*.45,((i%4-1.5)*2.4,(i//4-1)*2.4,i*.9),"#292d33",scale=(1.2,1,1.3),rough=1)
        act.shock(a,.8);act.shock(d,.9)
        def update(f):
            t=(f-1)/24
            for j,v in enumerate(fleet):v.location.y=y+(-8 if j<2 else 14)-max(0,1.5-t)*4
            if t<3.4:
                visible(g,True);visible(smoke.root,False)
                look_at(g,x+(-23 if int(t*1.4)%2 else 23),y-8)
            else:
                u=min(1,(t-3.4)/1.25);g.scale=(3.7*(1-u),)*3;visible(g,u<1)
                visible(smoke.root,True);smoke.root.location.z=z+6+5*u
                sun.data.energy=1.35+3*u;sun.data.color=(1,.83,.62)
                bg.inputs[1].default_value=.45+.65*u
        frames=[18,104,128];focus=(x,y+11,z+9);offset=(50,-68,28)
    elif role=="party":
        a,r=person("jax","jax",-4,0);d,dr=person("dad","dad",-7,2);n,nr=person("neighbor","red",0,0)
        b=p("bo_open_bin",4,0);p("bo_bin_lid",4,0,5.55)
        k=kit("padded_gift",x+4,y,z)
        k.box((2.0,.24,1.4),(0,-2.91,3.8),"#a8d5ec",bevel=.06)
        k.torus(2.5,.28,(0,0,5.39),"#f0e5ce")
        for i in range(3):
            q,qr=person("guest"+str(i),("kai","ben","milo")[i],-3+i*4,-5,0)
            act.wave(q,.4+i*.17,n=2)
        act.point(n,.3,at_xy=(x+4,y));act.shock(n,2.2)
        sun.data.energy=3.5;bg.inputs[1].default_value=1.05
        def update(f):pass
        focus=(x,y-1,z+3.2);offset=(3,20,5.5);frames=[65,116]
    elif role=="repair":
        a,r=person("jax","jax",-5,-4);d,dr=person("dad","dad",-1,-4)
        n,nr=person("neighbor","red",5,-4);m,mr=person("mechanic","ben",1,1,180)
        sh,sr=person("shadow","red",5,-8);shadow(sr)
        v=p("bo_rescue_truck",0,8,0,180)
        k=kit("key",x,y,z);k.torus(.22,.06,(0,0,0),"#b9c0ca");k.box((.10,.50,.08),(0,.40,0),"#b9c0ca")
        act.point(d,.5,at_xy=(x,y+8));m.move(.8,.3,{"rarm.swing":80},ease="smooth")
        a.move(1.7,.3,{"rarm.swing":80},ease="smooth")
        def update(f):held(mr if f<54 else dr,k.root,(0,0,0))
        focus=(x,y-2,z+3.6);offset=(8,-16,5);frames=[12,58]
    elif role=="court":
        k=kit("court",x,y,z);k.box((28,20,.08),(0,0,.04),"#658f91")
        for dx in (-14,0,14):k.box((.12,20,.025),(dx,0,.09),"#f6f3df")
        for dy in (-10,10):k.box((28,.12,.025),(0,dy,.09),"#f6f3df")
        k.torus(3,.045,(0,0,.1),"#f6f3df")
        for side in (-1,1):
            q=side*12;k.box((.35,.35,8),(q,0,4),"#414b56");k.box((.25,3.4,2),(q-side*1.2,0,7.8),"#f6f3df");k.torus(.67,.07,(q-side*2.05,0,7.1),"#b64d30")
        v=p("bo_rescue_truck",0,-24,0)
        a,r=person("jax","jax",-5,-3,180);d,dr=person("dad","dad",-2.45,-20.45)
        compact_sit(d,.05,dict(h=2.8,x=x-2.45,y=y-20.45,yaw=0),scene=S)
        crowd=[]
        for i,(dx,dy,avatar) in enumerate([(-6,2,"red"),(0,4,"ben"),(6,3,"kai"),(-11,4,"milo"),(11,5,"dad")]):
            q,qr=person("owner"+str(i),avatar,dx,dy,180)
            sh,sr=person("shadow"+str(i),avatar,dx,dy+2,180);shadow(sr)
            if abs(dx)>9:walk.walk(q,2.7,x+math.copysign(6,dx),y+dy,scene=S,gait="walk")
            crowd.append((qr,sr,i))
        act.point(a,.6,at_xy=(x,y-24))
        beams=[light("rescue beam","SPOT",(x+dx,y-14.4,z+3),(x+dx,y+4,z+2.5),0,(1,.91,.73)) for dx in (-3.5,3.5)]
        def update(f):
            t=(f-1)/24
            for beam in beams:
                beam.data.energy=75000 if t>=1.4 else 0
                beam.data.spot_size=math.radians(60)
            sun.data.energy=.35 if t<1.4 else .60
            bg.inputs[1].default_value=.20
            for qr,sr,i in crowd:
                # Only owners within the authored beam enter the return phase.
                start=1.5+i*.18 if i<3 else 3.25+(i-3)*.3
                u=max(0,min(1,(t-start)/.8))
                sr["root"].location=sr["root"].location.lerp(qr["root"].location,u)
                sr["root"].scale=(1-.95*u,1-.95*u,max(.015,1-u));visible(sr["root"],u<1)
        frames=[22,48,118];focus=(x,y-6,z+4);offset=(31,19,14)
    elif role=="ending":
        a,r=person("jax","jax",-3,0);n,nr=person("neighbor","red",1,0)
        m,mr=person("worker","ben",5,5);v=p("bo_rescue_truck",16,20,0,90)
        k=kit("bench",x+1,y+3,z);k.box((5.4,1.6,.25),(0,0,1.6),"#926b4c")
        for i in (-2.2,2.2):k.box((.4,1.4,1.5),(i,0,.75),"#687482")
        torch=p("bo_flashlight",1,0);torch.scale=(2.3,)*3
        n.move(.0,.3,{"rarm.swing":65,"rarm.raise":15},ease="smooth")
        act.point(a,.8,at_xy=(x+1,y));act.shock(n,1.8)
        jump.jump(n,2.25,dx=0,dy=3,height=2.2,scene=S)
        lamp=light("restored street lamp","SPOT",(x,y+3,z+14),(x,y,z),18000,(1,.87,.62))
        def update(f):
            held(nr,torch,(0,0,.23))
            torch.scale=(2.3,)*3
            if f>=95:nr["root"].location.z=max(nr["root"].location.z,z+1.74)
        frames=[20,82,116];focus=(x-1,y+1,z+3.2);offset=(-4,16,5)
    data=S.bake(24)
    light("later fill","AREA",(x+10,y+10,z+15),(x,y,z+4),1800,size=12)
    for f in frames:
        for name,r in rigs.items():pose(r,data["frames"][f-1]["actors"][name],z)
        update(f);bpy.context.view_layer.update()
        target=Vector(focus)
        if role=="ride":target.y+=max(0,((f-1)/24-.8)*4)
        pts=[]
        for n,r in rigs.items():
            if "shadow" not in n:pts.extend(r["parts"][part].matrix_world.translation.copy() for part in ("Head","Torso"))
        if role=="alley":pts.append(lid.matrix_world.translation.copy())
        if role=="party":pts.append(b.matrix_world.translation+Vector((0,0,3)))
        if role=="court":pts.append(v.matrix_world.translation+Vector((0,0,4)))
        if role=="ride":pts.append(van.matrix_world.translation+Vector((0,0,4)))
        shot_offset=readable_camera(target,offset,pts)
        name=role+"_"+str(f).zfill(3)
        rows.append(dict(role=role,frame=f,file=name+".png",center=[x,y,z],camera_offset=list(shot_offset),seconds=render(name,target,shot_offset,f),status="VISUAL_QA_PENDING"))
roles=[("alley",(663,-410),(4,10)),("ride",(420,-470),(11,15)),("dawn",(-150,-400),(32,30)),("party",(285,-433),(12,10))] if ep=="EP01" else [("repair",(835,-253),(9,12)),("court",(350,48),(18,15)),("ending",(285,-433),(12,10))]
for role,base,half in roles:
    try:stage_end(role,base,half)
    except Exception as e:
        import traceback;traceback.print_exc();rows.append(dict(role=role,status="HOLD",error=str(e)))
    finally:
        for ob in list(bpy.data.objects):
            if ob not in keep:bpy.data.objects.remove(ob,do_unlink=True)
        sun.data.energy=1.35;sun.data.color=(.83,.91,1);bg.inputs[1].default_value=.45
        bpy.context.view_layer.update()
        (out/"CLIMAX_QA.json").write_text(json.dumps(dict(episode=ep,scope="diagnostic frames, fleet placeholder and final timing pending",samples=rows),indent=2))
assert native.issubset(set(bpy.data.objects))
print("CLIMAX RESULTS:",json.dumps(rows))
