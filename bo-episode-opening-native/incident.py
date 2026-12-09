"""Incident sequence previews (EP01 plaza/bin, EP02 blackout/park).
Reuses native scene, JAX wardrobe, authored R6 motion, original prop Kit.
Staging times are local diagnostic times, not final voice timing.
"""
import sys, pathlib, os
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
from adaptation import *
from mathutils import Matrix
import creatures
from interaction_pose import compact_sit

MOTION=os.environ.get('BO_MOTION_PILOT')=='1'
if MOTION:
    sc.render.resolution_x=270;sc.render.resolution_y=480
    if hasattr(sc,'eevee'):
        for key in ('taa_samples','taa_render_samples'):
            if hasattr(sc.eevee,key):setattr(sc.eevee,key,4)

def giant(x,y,z):
    k=proplib.Kit("incident_eyeless")
    old=k.box
    def dark(size,pos,color,*args,**kw):
        if abs(pos[1]-1.78)<.001 and abs(pos[2]-6.95)<.001:return None
        if kw.get("emit",0):kw["emit"]=0;color="#1d232a"
        else:color={"#a2a6aa":"#303841","#b3b6b8":"#414952","#4f9a3f":"#39483c"}.get(color,color)
        return old(size,pos,color,*args,**kw)
    k.box=dark;creatures.gatekeeper(k,pose="down")
    k.root.location=(x,y,z);k.root.scale=(3.7,)*3
    return k.root

def shadow(rig):
    m=bpy.data.materials.new("incident silhouette");m.diffuse_color=(.014,.018,.029,1)
    m.use_nodes=True
    n=next(n for n in m.node_tree.nodes if n.type=="BSDF_PRINCIPLED")
    n.inputs["Base Color"].default_value=(.014,.018,.029,1);n.inputs["Roughness"].default_value=.95
    for o in rig["collection"].objects:
        if o.type=="MESH":
            for slot in o.material_slots:slot.material=m

def visible(root,on):
    for o in [root]+list(root.children_recursive):o.hide_render=not on

def held(rig,root,grip,orientation=None):
    # World-level basket and lid: align the existing physical handle with arm.
    arm=rig["parts"]["Right Arm"];bpy.context.view_layer.update()
    lo=Vector(tuple(min(v[j] for v in arm.bound_box) for j in range(3)))
    hi=Vector(tuple(max(v[j] for v in arm.bound_box) for j in range(3)))
    target=arm.matrix_world@Vector(((lo.x+hi.x)/2,(lo.y+hi.y)/2,lo.z+.16))
    rot=orientation or Matrix.Identity(3)
    root.matrix_world=Matrix.Translation(target-rot@Vector(grip))@rot.to_4x4()
def look_at(root,px,py):
    root.rotation_euler.z=math.atan2(-(px-root.location.x),py-root.location.y)
def readable_camera(focus,offset,targets):
    # Prefer a visible subject over an arbitrary angle; do not hide native trees.
    dg=bpy.context.evaluated_depsgraph_get()
    origin=Vector(focus);base=Vector(offset);variants=[base]
    for angle in (45,-45,90,-90,135,-135,180):
        q=Matrix.Rotation(math.radians(angle),3,"Z")@base
        variants.append(q)
        variants.append(Vector((q.x*.83,q.y*.83,max(3,q.z*.5))))
    def score(v):
        p=origin+v;good=0
        for pt in targets:
            delta=Vector(pt)-p;length=delta.length
            if length<.01:continue
            hit,loc,n,i,ob,m=sc.ray_cast(dg,p,delta.normalized(),distance=max(0,length-1.0))
            if not hit:good+=1
            elif ob.original not in native and (loc-Vector(pt)).length<2.0:good+=.7
        return good
    return max(variants,key=score)
def incident(role,base,half):
    x,y,z=choose(base,half);S=anim.Scene(ep+"_"+role,duration=5.5);rigs={}
    def person(name,avatar,dx,dy,yaw=0):
        a,r=cast(S,name,avatar,x+dx,y+dy,yaw);rigs[name]=r;return a,r
    def p(kind,dx,dy,dz=0,yaw=0):
        return prop(kind,x+dx,y+dy,z+dz,yaw)
    focus=(x,y,z+3);offset=(10,16,5)
    frames=[12,48,100]
    if role=="approach":
        a,r=person("jax","jax",-5,-6,0);d,dr=person("dad","dad",0,-6,0)
        n,nr=person("neighbor","red",4,4,180)
        a.move(0,.25,{"rarm.swing":45,"rarm.raise":15},ease="smooth")
        walk.walk(a,.4,x-5,y,scene=S,gait="walk");walk.walk(d,.6,x,y,scene=S,gait="walk")
        n.move(.2,.6,{"rarm.swing":80,"rarm.raise":40,"torso.pitch":-8},ease="smooth")
        n.move(1.5,.6,{"rarm.swing":115,"rarm.raise":35},ease="smooth")
        basket=p("bo_bread_basket",-4,-6);p("bo_open_bin",8,4);p("bo_bin_lid",8,4,5.55)
        def update(f):
            held(r,basket,(0,0,1.11),Matrix.Rotation(math.pi/2,3,"Z"))
        focus=(x-1,y,z+3);offset=(13,20,7);frames=[12,45]
    elif role=="bin":
        a,r=person("jax","jax",-7,-4,0);d,dr=person("dad","dad",-11,-5,0)
        n,nr=person("neighbor","red",0,-3.8,0)
        n.move(.0,.4,{"rarm.swing":105,"rarm.raise":-8,"head.nod":18},ease="smooth")
        act.shock(n,.7)
        # Separate original seat pose from standing pose; explicit occupancy.
        sit_scene=anim.Scene("bin_occupant",duration=2);seat_actor=sit_scene.actor("neighbor",avatar="red")
        compact_sit(seat_actor,.1,dict(h=.24,x=0,y=-.5,yaw=0),scene=sit_scene)
        seated=sit_scene.bake(fps=24)["frames"][36]["actors"]["neighbor"]
        b=p("bo_open_bin",0,0);lid=p("bo_bin_lid",0,0,5.55);other=p("bo_bin_lid",-5,0)
        basket=p("bo_bread_basket",-7,-4)
        a.move(0,.3,{"rarm.swing":45,"rarm.raise":15},ease="smooth")
        a.move(3.2,.4,{"rarm.swing":90,"rarm.raise":15},ease="smooth")
        g=giant(x+3,y+10,z);look_at(g,x,y)
        def update(f):
            t=(f-1)/24
            # The actor is inside the lifted bin; world transforms remain linked.
            if t<.95:
                visible(g,t>=.65);b.location=(x,y,z);lid.location=(x,y,z+5.55)
                lid.rotation_euler.x=0
                held(r,basket,(0,0,1.11))
            elif t<3.8:
                visible(g,True)
                u=max(0,min(1,(t-.95)/.8));u=u*u*(3-2*u)
                lift=min(5,max(0,(t-2.05)*5),max(0,(3.8-t)*10))
                b.location=(x,y,z+lift)
                # A short visible hop into the bin followed by the existing seated pose.
                if u<1:
                    nr["root"].location=nr["root"].location.lerp(Vector((x+seated["loc"][0],y+seated["loc"][1],z+seated["loc"][2])),u)
                    nr["root"].location.z+=4.4*math.sin(math.pi*u)
                    for name,e in seated["joints"].items():
                        joint=nr["joints"][name]
                        joint.rotation_euler=tuple(a+(b-a)*u for a,b in zip(joint.rotation_euler,e))
                else:
                    pose(nr,seated,z+lift);nr["root"].location.x+=x;nr["root"].location.y+=y
                open_angle=math.radians(-68)*min(1,max(0,(t-.95)/.18),max(0,(2.05-t)/.28))
                lid.rotation_euler.x=open_angle
                lid.location=Vector((x,y+2.45,z+lift+5.55))+Matrix.Rotation(open_angle,3,"X")@Vector((0,-2.45,0))
                if t<2.2:held(r,basket,(0,0,1.11))
                else:basket.location=(x-7,y-5,z);basket.rotation_euler=(0,0,0)
                if t>=3.2:
                    held(r,other,(0,0,.72),Matrix.Rotation(math.pi/2,3,"X"))
                bpy.context.view_layer.update()
                for arm in g.children:
                    if not arm.name.startswith("gk_arm_"):continue
                    sx=-1 if arm.name.startswith("gk_arm_L") else 1
                    if lift>0:
                        # Reach around the two sides of the lifted bin; preserve
                        # the author's long rigid arm rather than hiding the bin.
                        target=Vector((x+sx*5.1,y,z+lift+2.7))
                        local=g.matrix_world.inverted()@target-arm.location
                        arm.rotation_euler=local.to_track_quat("-Z","Y").to_euler()
                        arm.scale.z=max(.88,min(1.12,local.length/5.9))
                    else:
                        arm.rotation_euler=(math.radians(10),math.radians(sx*12),0);arm.scale=(1,1,1)
            else:
                b.location=(x,y,z);lid.location=(x,y,z+5.55);lid.rotation_euler.x=math.radians(-65)
                nr["root"].location=(x+4,y-3,z);look_at(g,x-7,y-4)
                for arm in g.children:
                    if arm.name.startswith("gk_arm_"):
                        arm.rotation_euler=(math.radians(15),0,0);arm.scale=(1,1,1)
                held(r,other,(0,0,.72),Matrix.Rotation(math.pi/2,3,"X"))
        frames=[31,65,87,110];focus=(x-1,y+1,z+6.5);offset=(22,-29,10)
        if MOTION:frames=list(range(20,92,3))
    elif role=="blackout":
        a,r=person("jax","jax",-5,-2,0);d,dr=person("dad","dad",0,0,0)
        sh,sr=person("dad_shadow","dad",0,0,0);shadow(sr)
        others=[]
        for i,(dx,dy,avatar) in enumerate([(-7,5,"ben"),(6,7,"kai"),(9,1,"red")]):
            q,qr=person("resident"+str(i),avatar,dx,dy,0);v,vr=person("shadow"+str(i),avatar,dx,dy,0);shadow(vr)
            act.shock(q,1.7+i*.15);others.append((qr,vr,dx,dy,i))
        act.shock(d,1.65);act.shock(a,1.85)
        truck=p("bo_cargo_truck",9,-16,0,0)
        k=kit("cabinet",x+9,y-3,z);k.box((2.5,1.7,3.5),(0,0,1.75),"#697782",bevel=.10);k.box((.7,.08,.7),(0,-.9,2.3),"#e2be57",bevel=.02)
        bulbs=[light("story street light","SPOT",(x+dx,y+dy,z+15),(x+dx,y+dy,z+2),15000,(1,.83,.58)) for dx,dy in [(0,0),(-7,5),(6,7),(9,1)]]
        def update(f):
            t=(f-1)/24;truck.location.y=y-16+min(3,max(0,t*2))
            for i,l in enumerate(bulbs):l.data.energy=15000 if t<1.45+i*.14 else 0
            rise=max(0,min(1,(t-1.65)/1.45));visible(sr["root"],rise>0)
            sr["root"].location=(x,y+2.2*rise,z);sr["root"].scale=(1,1,max(.015,rise))
            for qr,vr,dx,dy,i in others:
                u=max(0,min(1,(t-1.9-i*.15)/1.35));visible(vr["root"],u>0)
                vr["root"].location=(x+dx,y+dy+2*u,z);vr["root"].scale=(1,1,max(.015,u))
        frames=[12,37,76,110];focus=(x+1,y,z+4);offset=(13,-24,6)
    elif role=="park":
        a,r=person("jax","jax",-3,0,0);d,dr=person("dad","dad",0,0,0)
        sh,sr=person("dad_shadow","dad",0,-3,0);shadow(sr)
        walk.walk(a,.1,x-3,y+4,scene=S,gait="run");walk.walk(d,.2,x,y+4,scene=S,gait="run")
        walk.walk(sh,.4,x,y+1,scene=S,gait="run")
        a.move(1.35,.35,{"rarm.swing":88,"rarm.raise":-6},ease="smooth")
        arm=r["parts"]["Right Arm"];lamp=proplib.build("bo_flashlight",parent=arm);lamp.location=(0,0,-1.38)
        def update(f):
            t=(f-1)/24;bpy.context.view_layer.update()
            target=dr["parts"]["Torso"].matrix_world.translation;origin=arm.matrix_world@Vector((0,0,-1.38))
            lamp.rotation_euler=(arm.matrix_world.to_quaternion().inverted()@(target-origin).to_track_quat("Y","Z")).to_euler()
            on=1.7<=t<3.5
            small_props.set_lamps(lamp,on,energy=5500,angle_deg=38)
            if t>=1.7:
                u=min(1,(t-1.7)/1.1);sr["root"].location=sr["root"].location.lerp(dr["root"].location,u);sr["root"].scale=(1-.95*u,1-.95*u,max(.015,1-u))
                visible(sr["root"],u<1)
        frames=[43,82,104];focus=(x-1,y+3,z+3);offset=(14,8,5.5)
        if MOTION:frames=list(range(20,92,3))
    data=S.bake(24)
    light("incident fill","AREA",(x+10,y+10,z+15),(x,y,z+4),2600,size=12)
    for f in frames:
        states=data["frames"][f-1]["actors"]
        for name,r in rigs.items():pose(r,states[name],z)
        update(f);bpy.context.view_layer.update()
        if f==frames[0]:
            targets=[]
            for name,r in rigs.items():
                if "shadow" not in name or role=="park":
                    targets.extend(r["parts"][p].matrix_world.translation.copy() for p in ("Head","Torso","Left Leg","Right Leg"))
            if role=="bin":targets.extend([Vector((x,y,z+3)),Vector((x,y,z+7)),Vector((x,y-2,z+5.55))])
            if role=="blackout":targets.append(Vector((x+9,y-3,z+2)))
            offset=readable_camera(focus,offset,targets)
        name=role+"_"+str(f).zfill(3)
        sec=render(name,focus,offset,f)
        rows.append(dict(role=role,frame=f,file=name+".png",center=[x,y,z],seconds=sec,status="VISUAL_QA_PENDING"))
if __name__=="__main__":
    roles=[("approach",(285,-433),(12,10)),("bin",(285,-433),(15,15))] if ep=="EP01" else [("blackout",(600,-322.5),(12,10)),("park",(312.7,-198.7),(6,7))]
    if MOTION:roles=[q for q in roles if q[0]==("bin" if ep=="EP01" else "park")]
    for role,base,half in roles:
        try:incident(role,base,half)
        except Exception as e:
            import traceback;traceback.print_exc();rows.append(dict(role=role,status="HOLD",error=str(e)))
        finally:
            for ob in list(bpy.data.objects):
                if ob not in keep:bpy.data.objects.remove(ob,do_unlink=True)
            bpy.context.view_layer.update()
            (out/"INCIDENT_QA.json").write_text(json.dumps(dict(episode=ep,source_saved=False,timing="3-second motion pilot at 8 FPS from 24 FPS bake" if MOTION else "local diagnostic, not final narration",samples=rows),indent=2))
    assert native.issubset(set(bpy.data.objects))
    print("INCIDENT RESULTS:",json.dumps(rows))
    if MOTION:assert len(rows)==24 and all(q.get("file") for q in rows),"incomplete motion pilot"
