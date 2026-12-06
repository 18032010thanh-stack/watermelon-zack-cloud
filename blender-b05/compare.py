"""B05: production look candidates, three stills per episode, no video before QA."""
import bpy,sys,json,math,time
from pathlib import Path
from mathutils import Vector
args=sys.argv[sys.argv.index("--")+1:]
src,data,out=map(Path,args);out.mkdir(parents=True,exist_ok=True)
sys.argv=["blender","--",str(data),str(out),"smoke"];ns={}
exec(compile(src.read_text().split("reports=[]")[0],str(src),"exec"),ns)
profile=json.loads((out/"radial.json").read_text())
report=[]
def common(s,cam,stage):
    s.cycles.samples=24;s.cycles.adaptive_threshold=.05;s.render.resolution_x=1080;s.render.resolution_y=1920
    bg=s.world.node_tree.nodes["Background"];bg.inputs[0].default_value=(.009,.018,.044,1) if stage!=2 else (.022,.009,.041,1);bg.inputs[1].default_value=.28
    for o in list(s.objects):
        if o.type=="LIGHT":
            if o.name.startswith("Large"):o.data.energy=850;o.data.size=3.0
            elif o.name.startswith("Cool"):o.data.energy=1800;o.data.size=2.7
            else:o.data.energy=1300;o.data.size=3.5
def material_look(s):
    for m in bpy.data.materials:
        if not m.use_nodes:continue
        p=m.node_tree.nodes.get("Principled BSDF")
        if not p:continue
        if m.name.startswith("C") and m.name in ("C","O","H"):pass
        if m.name in ("C","O","H","Proton","Neutron"):
            p.inputs["Roughness"].default_value=.23 if m.name in ("C","O","Proton") else .34
            p.inputs["Coat Weight"].default_value=.18;p.inputs["Coat Roughness"].default_value=.2
            if m.name=="C":p.inputs["Base Color"].default_value=(.018,.037,.085,1)
            if m.name=="Proton":p.inputs["Base Color"].default_value=(.63,.20,.075,1)
            if m.name=="Neutron":p.inputs["Base Color"].default_value=(.13,.32,.62,1)
def cloud(s,cam):
    # Optically thin emissive volume: same calculated density, no occluding scattering shell.
    m=bpy.data.materials.new("Radial density display");m.use_nodes=True;nt=m.node_tree;nt.nodes.clear();n=nt.nodes;l=nt.links
    tex=n.new("ShaderNodeTexCoord");dist=n.new("ShaderNodeVectorMath");dist.operation="DISTANCE";dist.inputs[1].default_value=(.5,.5,.5);l(tex.outputs["Generated"],dist.inputs[0])
    ramp=n.new("ShaderNodeValToRGB");ramp.color_ramp.interpolation="LINEAR";r=ramp.color_ramp;r.elements.remove(r.elements[1])
    # Normalized radius uses 4 Bohr, with soft edge. Compress core/valence contrast.
    vals=profile["rho_e_bohr3"];radii=profile["r_bohr"];maxrho=max(vals);r.elements[0].position=0;r.elements[0].color=(1,1,1,1)
    for j in range(1,40):
        v=max(0,vals[j]/maxrho)**.28
        if j>=33:v*=max(0,(39-j)/6)
        e=r.elements.new(min(.499,radii[j]/8));e.color=(v,v,v,1)
    r.elements.new(.5).color=(0,0,0,1)
    l(dist.outputs["Value"],ramp.inputs[0]);mul=n.new("ShaderNodeMath");mul.operation="MULTIPLY";mul.inputs[1].default_value=1.4;l(ramp.outputs["Color"],mul.inputs[0])
    vol=n.new("ShaderNodeVolumePrincipled");vol.inputs["Density"].default_value=0;vol.inputs["Emission Color"].default_value=(.24,.48,1,1);l(mul.outputs[0],vol.inputs["Emission Strength"]);output=n.new("ShaderNodeOutputMaterial");l(vol.outputs["Volume"],output.inputs["Volume"])
    ns["sphere"]("Electron density - emissive visualization",(0,0,0),3.2,m)
    mark=ns["material"]("Exaggerated nucleus marker",(.8,.23,.08),.25);p=mark.node_tree.nodes["Principled BSDF"];p.inputs["Emission Color"].default_value=(1,.16,.03,1);p.inputs["Emission Strength"].default_value=4
    ns["sphere"]("Enlarged nucleus marker",(0,0,0),.17,mark)
    ns["camera_key"](cam,146,(0,-12.3,0),(0,0,0))
    return {"representation":"radially averaged computed density, display gamma 0.28, optically thin emission, enlarged nucleus"}
for stage in range(3):
    s,cam=ns["base"](stage)
    meta=[ns["molecule"],cloud,ns["nucleus"]][stage](s,cam);common(s,cam,stage);material_look(s)
    if stage==0:
        # Add close foreground and preserve background depth via focus on focal cluster.
        cam.data.dof.aperture_fstop=4.5
        f=53
    elif stage==1:f=146
    else:
        f=221;cam.data.lens=58
    s.frame_set(f);s.render.filepath=str(out/("look_%d.png"%stage))
    start=time.monotonic();bpy.ops.render.render(write_still=True);report.append({"stage":stage,"seconds":time.monotonic()-start,**meta})
    (out/"look-report.json").write_text(json.dumps(report,indent=2))
