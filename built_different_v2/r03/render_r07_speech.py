"""Render native Blender transparent dialogue strips from the measured R07 typography.
Only native font curves, no source image textures or AI graphics. Six prefix states
per line cover the 0.18s reveal at 30fps; fades and glow are post-compositing of
these rendered pixels. All positions use the same full-line glyph layout."""
import bpy,sys,json,argparse,hashlib,math,os
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument("--spec",required=True);p.add_argument("--font",required=True);p.add_argument("--out",required=True)
a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
spec=json.loads(Path(a.spec).read_text());style=spec["style"]
font_path=Path(a.font);assert hashlib.sha256(font_path.read_bytes()).hexdigest()==spec["font"]["sha256"]
out=Path(a.out).resolve();out.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene;s.render.engine="CYCLES";s.cycles.device="CPU";s.cycles.samples=32
s.cycles.use_adaptive_sampling=False;s.cycles.use_denoising=False
s.render.film_transparent=True;s.render.image_settings.file_format="PNG";s.render.image_settings.color_mode="RGBA";s.render.image_settings.color_depth="8"
W,H=style["strip_width"],style["strip_height"]
s.render.resolution_x=W;s.render.resolution_y=H;s.render.resolution_percentage=100;s.render.fps=30
s.view_settings.view_transform="Standard";s.view_settings.look="None";s.view_settings.exposure=0;s.view_settings.gamma=1
s.render.use_persistent_data=True
camd=bpy.data.cameras.new("Pixel-registered speech camera");camd.type="ORTHO";camd.sensor_fit="HORIZONTAL";camd.ortho_scale=W;camd.clip_start=.1;camd.clip_end=1000
cam=bpy.data.objects.new(camd.name,camd);s.collection.objects.link(cam);cam.location=(0,0,100);cam.rotation_euler=(0,0,0);s.camera=cam
vf=camd.view_frame(scene=s);assert abs(max(v.x for v in vf)-min(v.x for v in vf)-W)<.01 and abs(max(v.y for v in vf)-min(v.y for v in vf)-H)<.01
font=bpy.data.fonts.load(str(font_path),check_existing=True)
def linear(v):
    v=v/255.
    return v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4
def material(name,c):
    m=bpy.data.materials.new(name);m.use_nodes=True;n=m.node_tree.nodes;n.clear()
    e=n.new("ShaderNodeEmission");e.inputs["Color"].default_value=tuple(linear(v) for v in c)+(1,);e.inputs["Strength"].default_value=1
    o=n.new("ShaderNodeOutputMaterial");m.node_tree.links.new(e.outputs[0],o.inputs["Surface"]);return m
white=material("EP03 measured white",style["white_srgb"]);red=material("EP03 measured red",style["red_srgb"])
def glyph(ch,name,mat):
    c=bpy.data.curves.new(name,"FONT");c.body=ch;c.font=font;c.align_x="LEFT";c.align_y="BOTTOM_BASELINE";c.size=1;c.extrude=0;c.resolution_u=24
    o=bpy.data.objects.new(name,c);s.collection.objects.link(o);c.materials.append(mat)
    bpy.context.view_layer.update()
    return o
def bounds(o):
    bpy.context.view_layer.update()
    return min(v[0] for v in o.bound_box),max(v[0] for v in o.bound_box),min(v[1] for v in o.bound_box),max(v[1] for v in o.bound_box)
measure=glyph("H","Cap metric",white);_,_,lo,hi=bounds(measure);assert hi-lo>0
size=style["cap_height_px"]/(hi-lo);baseline=-(hi+lo)*size/2
bpy.data.objects.remove(measure,do_unlink=True)
receipts=[]
for cue in spec["cues"]:
    text=cue["text"];start=text.index(cue["emphasis"]);end=start+len(cue["emphasis"])
    glyphs=[];widths=[]
    for i,ch in enumerate(text):
        if ch==" ":glyphs.append(None);widths.append(size*.24);continue
        o=glyph(ch,cue["id"]+"_"+str(i),red if start<=i<end else white)
        low,high,_,_=bounds(o);w=(high-low)*size;assert w>0
        glyphs.append((o,low));widths.append(w)
    track=style["tracking_px"];natural=sum(widths)+track*(len(text)-1)
    stretch=min(1.,style["max_width_px"]/natural);total=natural*stretch;cursor=-total/2
    for item,w in zip(glyphs,widths):
        if item:
            o,low=item;o.data.size=size;o.scale.x=stretch
            o.location=(cursor-low*size*stretch,baseline,0)
        cursor+=(w+track)*stretch
    # Unique prefix states are reusable for every frame in the corresponding hold.
    counts=sorted(set(min(len(text),math.ceil(len(text)*min(1.,k/(style["reveal_seconds"]*30)))) for k in range(1,7))|{len(text)})
    for count in counts:
        for i,item in enumerate(glyphs):
            if item:item[0].hide_render=i>=count
        dest=out/f"{cue['id']}_{count:02d}.png"
        s.render.filepath=str(dest);bpy.ops.render.render(write_still=True)
        receipts.append({"cue":cue["id"],"visible_characters":count,"file":dest.name,"sha256":hashlib.sha256(dest.read_bytes()).hexdigest(),"cap_height_px":style["cap_height_px"],"full_line_width_px":total})
    for item in glyphs:
        if item:bpy.data.objects.remove(item[0],do_unlink=True)
r={"status":"NATIVE_SPEECH_STRIPS_NOT_FINAL","engine":"CYCLES","version":bpy.app.version_string,"font_sha256":spec["font"]["sha256"],"spec_sha256":hashlib.sha256(Path(a.spec).read_bytes()).hexdigest(),"width":W,"height":H,"records":receipts,"source_revision":os.environ.get("GITHUB_SHA","unknown"),"no_image_textures":True}
(out/"speech_receipt.json").write_text(json.dumps(r,indent=2)+"\n")
print("NATIVE_SPEECH_STRIPS",len(receipts),flush=True)
