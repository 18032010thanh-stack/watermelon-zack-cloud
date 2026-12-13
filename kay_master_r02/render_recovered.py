"""Native R02: keep recovered static art and editable point-control actors.
No image textures. Preserve selected V5 native header; reuse R01 rig functions.
"""
import bpy,sys,os,json,hashlib
import numpy as np
from pathlib import Path
sys.path.insert(0,str(Path.cwd()))
from kay_master import native_study as r1
from shredder.render import render_mesh as rm
P=r1.P
D=r1.D
OUT=Path("output/r02").resolve();OUT.mkdir(parents=True,exist_ok=True)
def color_vertices(ob,c):
    m=ob.data
    if len(m.vertices)==0:return
    attr=m.color_attributes.new(name="Display_RGB",type="FLOAT_COLOR",domain="POINT")
    arr=np.tile(np.array(c,np.float32),(len(m.vertices),1))
    attr.data.foreach_set("color",arr.ravel())
    m.color_attributes.active_color=attr
def native_header_and_rig_colors():
    # Workbench VERTEX color is the original EP01 renderer contract.
    # Convert native approved text to actual meshes; preserve object geometry and colors.
    for ob in list(bpy.context.scene.objects):
        if ob.type in ("FONT","CURVE"):
            c=tuple(ob.color)
            bpy.ops.object.select_all(action="DESELECT");ob.select_set(True);bpy.context.view_layer.objects.active=ob
            bpy.ops.object.convert(target="MESH")
            ob=bpy.context.view_layer.objects.active
            color_vertices(ob,c)
        elif ob.type=="MESH":
            color_vertices(ob,tuple(ob.color))
def plate_meshes(path):
    w,h,coords,colors,tol=rm.read_cache(path)
    assert (w,h)==(1080,1920) and tol==1
    x,y,dx,dy=coords
    # Exclude the header: exact approved native header is retained.
    top=np.maximum(y,205);bottom=y+dy
    ok=bottom>top
    x,top,dx,dy=[a[ok] for a in (x,top,dx,bottom-top)]
    colors=colors[ok]
    groups=np.searchsorted(np.array([205,586,965,1342,1720]),top+dy*.5,side="right")
    tile=(x+dx*.5<225).astype(np.int32)
    records=[]
    for group in range(1,6):
        for side in range(2):
            sel=np.flatnonzero((groups==group)&(tile==side))
            n=len(sel)
            if not n:continue
            xx,yy,ww,hh=[v[sel] for v in (x,top,dx,dy)]
            verts=np.zeros((n,4,3),dtype=np.float32);verts[:,:,2]=0
            verts[:,0,:2]=np.stack([xx,h-yy],axis=-1)
            verts[:,1,:2]=np.stack([xx+ww,h-yy],axis=-1)
            verts[:,2,:2]=np.stack([xx+ww,h-yy-hh],axis=-1)
            verts[:,3,:2]=np.stack([xx,h-yy-hh],axis=-1)
            tri=(np.arange(n,dtype=np.int32)[:,None,None]*4+np.array([[0,1,2],[0,2,3]],dtype=np.int32)).reshape(-1)
            name=("LANE_%d_"%group)+("machine_region" if side else "environment_region")
            me=bpy.data.meshes.new(name);me.vertices.add(n*4);me.vertices.foreach_set("co",verts.ravel())
            me.loops.add(n*6);me.loops.foreach_set("vertex_index",tri)
            me.polygons.add(n*2);me.polygons.foreach_set("loop_start",np.arange(n*2,dtype=np.int32)*3);me.polygons.foreach_set("loop_total",np.full(n*2,3,dtype=np.int32))
            col=np.ones((n,4,4),dtype=np.float32);col[:,:,:3]=colors[sel]
            attr=me.color_attributes.new(name="Reference_Display_RGB",type="FLOAT_COLOR",domain="POINT")
            attr.data.foreach_set("color",col.ravel());me.color_attributes.active_color=attr;me.update()
            ob=bpy.data.objects.new(name,me);bpy.context.scene.collection.objects.link(ob)
            ob["kind"]="Recovered static screen-space geometric tile; not articulated mechanical parts"
            records.append({"object":name,"quads":n})
    return records
s=r1.configure()
keys=D["opening"];controls=r1.rig(0,[(q["frame"]-47,r1.points(q,0)) for q in keys])
for i,q in enumerate(D["other_frame60"],1):r1.rig(i,[(1,r1.points(q,i))])
native_header_and_rig_colors()
regions=plate_meshes("/tmp/kay_r02/plate/frame_000060.qmsz")
s.display.shading.color_type="VERTEX";s.display.render_aa="OFF"
s.render.dither_intensity=0
s.frame_start=1;s.frame_end=43
s["study"]="R02 art geometry recovery from V5 f60 with independent pose controls"
s["limits"]="Camera locked plate; recovered regions not mechanical subassemblies; hand annotated pose approximations"
for f,name in [(13,"R02_f60.png"),(37,"R02_f84_static_art.png")]:
    s.frame_set(f);bpy.context.view_layer.update();s.render.filepath=str(OUT/name);bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/"R02_art_and_controls.blend"),compress=True)
files={p.name:{"bytes":p.stat().st_size,"sha256":hashlib.file_digest(p.open("rb"),"sha256").hexdigest()} for p in OUT.iterdir() if p.is_file()}
assert not any(im.source in ["FILE","MOVIE","SEQUENCE"] for im in bpy.data.images)
(OUT/"render_receipt.json").write_text(json.dumps({"baseline":D["baseline"],"blender":bpy.app.version_string,"engine":s.render.engine,"regions":regions,"quads":sum(x["quads"] for x in regions),"pose_control_count":len(controls),"no_image_textures":True,"files":files,"status":"candidate_requires_visual_motion_QA"},indent=2))
