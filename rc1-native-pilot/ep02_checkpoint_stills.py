import os,sys,pathlib,hashlib,json,math,zlib,base64
from pathlib import Path
import bpy
from mathutils import Vector,Euler
def require(ok,msg):
    if not ok: raise RuntimeError(msg)
def sha(p):
    h=hashlib.sha256()
    with Path(p).open("rb") as f:
        for chunk in iter(lambda:f.read(1<<20),b""):h.update(chunk)
    return h.hexdigest()
require(os.environ.get("GITHUB_ACTIONS")=="true","GitHub Actions only")
root=Path.cwd();out=Path(sys.argv[sys.argv.index("--")+1]).resolve();out.mkdir(parents=True,exist_ok=True)
case=sys.argv[sys.argv.index("--")+2]
encoded={
"b01":"eNrtmEtv4zYQx79KobMicB585ba3HvZU9NBdwzC0jpy4cazAUtIGQb57h6Tkp2LHSVr0sAc/xKEozvA3wz/1nDX1w2paTWar8q5qssuR8blVuXW5MznIBSqdI9hxnv0ob6vs8jmb3Us/5Dxrqja7zO7qq2q1nEzn7dNkWbbzxyrLs3La1qsm9F5VzfyqWoaet+VcTH3DpLkpr+q/uvaXPPuznktrvZLhwo2/ywC1WP/49l3u+rUqr9YXX6tZ+8uX1V1o+P5NGn6bX9/stsQuX6vrvS6bFnngUlyWq7aa3izn03IxmZbLq/lV2VaTHwrknnVQngcdes4W9VSs2tiCFRuF+QVYLoCMY8ihsAYsoITuqRQ/VaE6J5st/0YXoT18AXjM5ZfYw7j3eKQKIqBoUKDlB8B5N94OwijYlOW8H2m8E5H4BDTGRlue7Jv4jLrG3Ts3pvVNErFZOZWILR8Wizx7nIsb7eqhehlY0+edrhunO6f6Mbcns3ZlezKnprm5acu3Vz3Id4O+5djQQtrCrhdSS4D9uHN6Vi6aarOoL3L/tLwL7t3XgRbNMgw6Ixl0AUZWzBrjfQ5QMDmvjIzTlqvrkD3xkWSN0qZjh8l7l5sCDToXHrmqF4sOnln9mF0yFhgQAUnAvztD8xT/IHmFYTYPMrTY2zS//N34KjL6zfgq/Sq+kV7q8B2il8Afp1eZn/SeRe/2OgZ63XjL6WPwyp3aWQ7lAgwXSmtGyrnggAPss8ugDVN6IHrrOLJLFHvuoyu5IOM6xD10gz9aK7I9u9izyyB1690AG2HS8wmAw7OtpFxEOLhC1YXS2wSD1g6iHSXrwmSVdry78lSgA21DL6+dH1pn6aLZUzTFPgeQpDhYeg3otf2Q6qy5qae32cfBliCk8RWr5IYi9AMZS+ZdqCuH5j24pykhHWNeF37DPCPwGcyTYEycmCfLStZHEoGUVfwh5jUUXjMod4p56pl3MhK9v2hb0rHCHi3aGBgPoUTulmMbeNmNkpoAiNxLYPZpV1bbQLs8m/Qw7RK6aEldDjChfgpDpCfjv4g5exv5FVc7yk3c6nYoJw0mAAfE2g+SzkICvk47S3xjxUgjDBGfRhimnpRIiTQ7Re64VtGiCxMAKFIFzyEfDHqTyGfBwetAPiNb/THyVYEKPJhT5HNHPqA+C3vjC+dkDjZ47cgqOq1VZEm7cIPvodwUejTadfFO5AfdvEuFWBEhFj8g3y3PwcJb8ohp4UOfAXKMJh8JRMmkYfWikXnd4/PTIGxs1seRJaJpYxMUzH4WGJdcAHI4mAQakVMRIXb6FQ0XIEsBcTiYCA6C8F2PcpgMWrIhFiUp1CeVj5V0C8UQraG35gKbwnvZNkIuaC0zlpoQVbt3VtkB1e6VSRgyodTdkAvKW8Ih1S4JI5Wdh1S7lRrQ54Luc8GYc5WPzMNspDvDSeXTFx3gg0wQIijJACCVIPQxkLuZIFXTmmPCXdmucH6CcP8k6CW1O30m2R1dIykJhwKHdSh0631oT6mZ4d1r68gC4QVK32tfyJnd/W0DOq83ZnT2GOW0pXUsgnoz5c6GY6icThPlBuV4GrQOeqeBDiu+9xu6PMaTqagjOpNxOeFCz7jpGMcodd7PuBxSyLz1eIraxIpu5WyzU/O5qzpIUdBI2L0+BF02x+PvV1S3c/wE/X8EuvOgDCfQRUwB2QC6yHHgD4EuFd8zHWj6fdBtD7p+kVHuV3V4czqSv9VsVk3b7mJa3rfzetmbHqtlb1nU9a3gsAwBDS8sm2m5qHbSZE3DKMr2vP9CQTjsqeHCbbd4G67StzaxEYoQ2/g54youV3l3P2nasu1eki7KZRveBV8vyqYJZ4ue3kFTfI32H9qOTCWaxi//AFBSDQQ=",
"b05":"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"}
expected={"b01":"9c10d94d7cec048a1d7b4b7a0f6225b6763fb3416a07450e2bfcb58a673ec3f8","b05":"f6ec1e1e0f91541871b49c6c44c09b7717d8f52e26609f3f1199c1ea3e925532"}
raw=zlib.decompress(base64.b64decode(encoded[case]))
require(hashlib.sha256(raw).hexdigest()==expected[case],"sample data drift")
payload=json.loads(raw);data=payload["bake"];scales=payload["scales"];lamp_states=payload["lamp_states"];last=len(data["frames"]);first=1
require(last==7 and data["fps"]==24,"sample size")
author=root/"engine/bounce/render/blender_render.py";sets_path=author.with_name("sets.py")
require(sha(author)=="77a85c97b1ec1a3e00bd2c32dd770f15a306d145fb52e7a5246df171e053a33f" and sha(sets_path)=="487575bd32384d97447e6d92ad01eb362689dd945875c8ae8ed6c8ddf334e261","author drift")
native_path=Path(bpy.data.filepath);native_hash=sha(native_path)
require(native_hash=="343f04b51ff2d01c46dc9eab9b1773e885ac18041074a64ebf563d5bbeff95f9","native drift")
native=set(bpy.context.scene.objects)
before={o:(o.data,o.parent,tuple(tuple(row) for row in o.matrix_basis),o.hide_render,o.hide_viewport) for o in native}
def assert_native():
    require(native.issubset(set(bpy.context.scene.objects)),"native removed")
    for o,(d,p,m,hr,hv) in before.items():
        require(o.data==d and o.parent==p and tuple(tuple(row) for row in o.matrix_basis)==m and o.hide_render==hr and o.hide_viewport==hv,"native changed "+o.name)
sys.path[:0]=[str(root/"engine/bounce"/p) for p in ("core","moves","camera","render")]+[str(root/"engine/blender")]
import sets as bsets
profiles={
"009":([326.654449,-223.136826,20.354141],[322.897858,-223.121429,4.250011]),
"013":([326.654419,-275.636841,20.354145],[322.897827,-275.62146,4.250013]),
"023":([221.730347,-223.136841,20.354143],[225.473755,-223.12146,4.25001]),
"024":([573.604614,-178.136841,20.354147],[567.404602,-171.886841,4.250008])}
data["set"]="modern_city_native"
data["look"]=dict(exposure=.3,sat=1.08,contrast=.06,ambient=dict(color="#7d88c6",strength=.54),sun=dict(energy=2.25,az=155.,angle=6.))
# Native ray-checked camera candidate search, retaining poses and source geometry.
import shots
scene0=bpy.context.scene
bpy.context.view_layer.update()
dg0=bpy.context.evaluated_depsgraph_get()
def unobstructed(a,b):
    a,b=Vector(a),Vector(b);delta=b-a
    return delta.length<.1 or not scene0.ray_cast(dg0,a,delta.normalized(),distance=max(.001,delta.length-.12))[0]
def proxy_points(st,scale):
    x,y,z=st["loc"]; sx,sy,sz=scale
    return [(x+dx*sx,y+dy*sy,z+dz*sz) for dx in (-1.5,1.5) for dy in (-.9,.9) for dz in (.1,5.4)]
camera_report=[]
for fi,(frame,source_frame) in enumerate(zip(data["frames"],payload["source_frames"])):
    old=frame["cam"]
    focus="resident" if case=="b01" or source_frame==260 else ("helper" if source_frame==286 else "dad")
    require(frame["actors"][focus]["vis"],"focus not visible")
    subjects=[focus]
    sh=focus+"_shadow"
    if sh in frame["actors"] and frame["actors"][sh]["vis"]:
        subjects.append(sh)
    pts={name:proxy_points(frame["actors"][name],scales[name][fi] if name in scales else (1,1,1)) for name in subjects}
    targets=[p for rows in pts.values() for p in rows]
    mid=Vector(tuple((min(p[k] for p in targets)+max(p[k] for p in targets))/2 for k in range(3)))
    mid.z+=.55
    def assess(cam):
        xy={name:[shots.project(cam,p) for p in rows] for name,rows in pts.items()}
        inside=sum(.025<=u<=.975 and .025<=v<=.975 and d>0 for rows in xy.values() for u,v,d in rows)
        clear_count=sum(unobstructed(cam["pos"],p) for p in targets)
        focus_h=max(v for u,v,d in xy[focus])-min(v for u,v,d in xy[focus])
        return clear_count,inside,focus_h
    oldclear,oldinside,oldh=assess(old)
    total=len(targets)
    chosen=old; chosen_meta={"mode":"original"}; best=None; trials=0
    if oldclear<total or oldinside<total or oldh<.26:
        origin=Vector(old["pos"])-mid
        original_az=math.degrees(math.atan2(origin.x,origin.y))
        for az_delta in (0,25,-25,55,-55,90,-90,135,-135,180):
            az=math.radians(original_az+az_delta)
            for el_deg in (12,25,38,0):
                el=math.radians(el_deg)
                direction=Vector((math.sin(az)*math.cos(el),math.cos(az)*math.cos(el),math.sin(el)))
                for distance in (12,16,20,25,31):
                    for fov in (45,55):
                        c=dict(pos=list(mid+distance*direction),target=list(mid),roll=0.,fov=float(fov),sx=0.,sy=.04)
                        cc,ic,h=assess(c);trials+=1
                        if cc==total and ic==total:
                            score=(1,min(h,.65),-abs(az_delta),-distance)
                        else:
                            score=(0,cc/total,ic/total,min(h,.65))
                        if best is None or score>best[0]:
                            best=(score,c,cc,ic,h,az_delta,el_deg,distance)
        if best is not None:
            _,c,cc,ic,h,az_delta,el_deg,distance=best
            if (cc==total and ic==total and h>=.26) or cc>oldclear or (cc==oldclear and ic>oldinside):
                chosen=c;chosen_meta=dict(mode="native_sweep",az_delta=az_delta,el=el_deg,distance=distance)
    cc,ic,h=assess(chosen)
    frame["cam"]=chosen
    camera_report.append(dict(source_frame=source_frame,subjects=subjects,points=total,old_clear=oldclear,new_clear=cc,old_inside=oldinside,new_inside=ic,old_height=oldh,new_height=h,trials=trials,selection=chosen_meta,scope="native ray and axis-aligned proxy; no posed mesh or temporal camera approval"))
(out/"CAMERA_SWEEP_RECEIPT.json").write_text(json.dumps(camera_report,indent=2))

bake=out/"sample_bake.json";bake.write_text(json.dumps(data,sort_keys=True))
bsets.SET_LOOK["modern_city_native"]="night"; lamps={}
def native_build(name,scene,look):
    require(name=="modern_city_native","unexpected set")
    bsets.sky(scene,"night",look)
    s=look["sun"];bsets.sun(s["energy"],s["elev"],s["az"],s["color"],s["angle"],s.get("shadow",True))
    for lens in lamp_states[0]:
        suffix=lens.rsplit(".",1)[-1];pos,aim=profiles[suffix]
        light=bpy.data.lights.new("EP02_ref_"+suffix,"SPOT");ob=bpy.data.objects.new(light.name,light);scene.collection.objects.link(ob)
        ob.location=pos;ob.rotation_euler=(Vector(aim)-Vector(pos)).to_track_quat("-Z","Y").to_euler()
        light.color=(1,.82,.52);light.spot_size=math.radians(64);light.spot_blend=.32
        mat=bsets.emit_mat("EP02_lens_"+suffix,"#ffe3ad",3.0)
        for n in (lens,"bulbs."+suffix):
            part=scene.objects[n];require(len(part.material_slots)>0,"missing native lens material")
            for slot in part.material_slots:slot.link="OBJECT";slot.material=mat
        strength=next(n for n in mat.node_tree.nodes if n.type=="EMISSION").inputs["Strength"]
        for i,state in enumerate(lamp_states,1):
            on=state[lens];light.energy=28000 if on else 0;strength.default_value=3. if on else 0.
            light.keyframe_insert("energy",frame=i);strength.keyframe_insert("default_value",frame=i)
        lamps[lens]=(light,strength)
    return dict(night=True,look=look)
bsets.build=native_build
def bind(rigs,data):
    for name,rows in scales.items():
        rig=rigs[name];mat=bsets.mat("EP02_shadow_"+name,"#08090e",rough=.95,spec=0)
        node=next(n for n in mat.node_tree.nodes if n.type=="BSDF_PRINCIPLED")
        require(node.inputs["Emission Strength"].default_value==0,"shadow emission")
        meshes=[o for o in rig["collection"].objects if o.type=="MESH"];require(bool(meshes),"missing shadow meshes")
        for ob in meshes:
            require(len(ob.material_slots)>0,"missing material")
            for slot in ob.material_slots:slot.link="OBJECT";slot.material=mat
        for i,scale in enumerate(rows,1):
            rig["root"].scale=scale;rig["root"].keyframe_insert("scale",frame=i)
def attest(scene,cam,rigs,data,samples,res):
    assert_native();require(scene.camera==cam and scene.render.engine=="BLENDER_EEVEE","camera or engine drift")
    require([scene.render.resolution_x,scene.render.resolution_y]==res==[540,960] and samples==16,"profile mismatch")
    for i,f in enumerate(data["frames"],1):
        scene.frame_set(i);bpy.context.view_layer.update()
        require((cam.location-Vector(f["cam"]["pos"])).length<.001,"camera drift")
        for name,st in f["actors"].items():
            rig=rigs[name];require((rig["root"].location-Vector(st["loc"])).length<.001,"root drift")
            for part,angles in st["joints"].items():
                require(all(abs(math.sin((a-b)/2))<.001 for a,b in zip(rig["joints"][part].rotation_euler,angles)),"joint drift")
            if name in scales:
                require((rig["root"].scale-Vector(scales[name][i-1])).length<.001,"scale drift")
        for lens,(light,strength) in lamps.items():
            require(abs(light.energy-(28000 if lamp_states[i-1][lens] else 0))<.001,"lamp drift")
    scene.frame_set(1)
    (out/"RUNTIME_RECEIPT.json").write_text(json.dumps(dict(status="RENDERING",scope="ACTUAL_CHECKPOINT_SPARSE_FALLBACK_STILLS_NOT_PRODUCTION",case=case,source_frames=payload["source_frames"],input_sha256=expected[case],bake_sha256=sha(bake),native_sha256=native_hash,native_objects=len(native),resolution=res,samples=samples),indent=2))
def finish():
    assert_native();require(sha(native_path)==native_hash,"native input changed")
    files=sorted((out/"frames").glob("*.png"));require(len(files)==last,"missing frames")
    p=out/"RUNTIME_RECEIPT.json";r=json.loads(p.read_text());r.update(status="TECHNICAL_RENDER_COMPLETE",files={f.name:sha(f) for f in files});p.write_text(json.dumps(r,indent=2))
code=author.read_text()
for old,new in {
"# hand props (phone / camera)":"EP02_BIND(rigs,data)\n# hand props (phone / camera)",
"bpy.ops.wm.read_factory_settings(use_empty=True)":"# retain native scene",
"for ob in list(bpy.data.objects) + [cam.data]:":"for ob in [o for o in bpy.data.objects if o not in EP02_NATIVE] + [cam.data]:",
"bpy.ops.render.render(animation=True)":"EP02_ATTEST(scene,cam,rigs,data,SAMPLES,RES)\nbpy.ops.render.render(animation=True)\nEP02_FINISH()"
}.items():
    require(code.count(old)==1,"anchor drift");code=code.replace(old,new,1)
sc=bpy.context.scene;sc.render.fps_base=1;sc.frame_step=1;sc.render.use_persistent_data=False
sys.argv=["blender","--",str(bake),str(out/"frames"),"--res","540x960","--samples","16","--frames",f"1-{last}","--quality","preview","--blur","0","--dof","-1"]
exec(compile(code,str(author),"exec"),dict(__file__=str(author),__name__="__main__",EP02_NATIVE=native,EP02_ATTEST=attest,EP02_FINISH=finish,EP02_BIND=bind))
