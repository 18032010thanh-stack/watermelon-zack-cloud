"""Render the actual animated speech typography as a transparent Blender layer.
No generated images, no pixel reconstruction. Head/camera tracking comes from
the exact source scene. Text is an editorial dramatization, not a quote.
"""
import bpy,os,json,pathlib,hashlib
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
class DialogueLayer:
    def __init__(self,source_scene,camera,cue,scale,out):
        self.source=source_scene;self.camera=camera;self.cue=cue
        self.out=pathlib.Path(out);self.out.mkdir(parents=True,exist_ok=True)
        self.scene=bpy.data.scenes.new("R04 speech typography only")
        s=self.scene;s.render.engine="CYCLES";s.cycles.samples=8
        s.cycles.use_denoising=False;s.render.film_transparent=True
        s.render.resolution_x=1440;s.render.resolution_y=2560
        s.render.resolution_percentage=scale;s.render.fps=30
        s.render.image_settings.file_format="PNG"
        s.render.image_settings.color_mode="RGBA"
        s.render.image_settings.color_depth="8"
        s.render.threads_mode="FIXED";s.render.threads=4
        s.view_settings.view_transform="Standard"
        s.view_settings.exposure=0;s.view_settings.gamma=1
        try:s.view_settings.look="None"
        except TypeError:pass
        world=bpy.data.worlds.new("Transparent speech world")
        world.use_nodes=True;world.node_tree.nodes.get("Background").inputs[1].default_value=0
        s.world=world
        cd=bpy.data.cameras.new("Speech orthographic camera");cd.type="ORTHO";cd.ortho_scale=2.0
        cd.sensor_fit="VERTICAL"
        cam=bpy.data.objects.new("Speech orthographic camera",cd)
        s.collection.objects.link(cam);cam.location=(0,0,10);s.camera=cam
        f=cd.view_frame(scene=s);self.x0=min(v.x for v in f);self.y0=min(v.y for v in f)
        self.W=max(v.x for v in f)-self.x0;self.H=max(v.y for v in f)-self.y0
        assert abs(self.W/self.H-9/16)<.002
        font_candidates=[
            "/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-Bold.ttf",
            "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"]
        font_path=next((p for p in font_candidates if os.path.isfile(p)),None)
        assert font_path,"No suitable local bold font; do not silently change the dialogue typeface"
        self.font=bpy.data.fonts.load(font_path)
        self.font_path=os.path.basename(font_path)
        self.white=self.material("Speech white",(.91,.91,.91,1))
        self.red=self.material("Speech emphasized red",(.60,.027,.039,1))
        self.shadow=self.material("Speech subtle dark offset",(.008,.008,.008,1))
        self.words=[]
        for i,word in enumerate(cue["words"]):
            obj=self.word(word,self.red if i>=cue["red_from"] else self.white)
            shadow=self.word(word,self.shadow)
            self.words.append((obj,shadow))
        # Evaluate real glyph bounds in the isolated scene, not guessed widths.
        metrics=[]
        old=bpy.context.window.scene if bpy.context.window else None
        try:
            if bpy.context.window:bpy.context.window.scene=s
            s.view_layers[0].update()
            depsgraph=bpy.context.evaluated_depsgraph_get()
            for obj,shadow in self.words:
                bb=obj.evaluated_get(depsgraph).bound_box
                metrics.append((min(v[0] for v in bb),max(v[0] for v in bb),
                                min(v[1] for v in bb),max(v[1] for v in bb)))
        finally:
            if old is not None:bpy.context.window.scene=old
        maxh=max(v[3]-v[2] for v in metrics)
        assert maxh>.01
        # Actual cap-height is 1.7 percent of portrait height, similar to the
        # compact local dialogue labels in the provided R07 reference.
        self.sy=.017*self.H/maxh;self.sx=.76*self.sy
        self.gap=.007*self.W
        width=sum((m[1]-m[0])*self.sx for m in metrics)+self.gap*(len(metrics)-1)
        if width>.48*self.W:
            factor=.48*self.W/width;self.sy*=factor;self.sx*=factor;self.gap*=factor
        self.metrics=metrics;self.width=sum((m[1]-m[0])*self.sx for m in metrics)+self.gap*(len(metrics)-1)
        self.min_y=min(m[2] for m in metrics)*self.sy
        self.max_y=max(m[3] for m in metrics)*self.sy
        self.receipts=[]
        self.layout_gate=os.environ.get("BUILT_DIALOGUE_LAYOUT_GATE")=="1"
    @staticmethod
    def material(name,color):
        m=bpy.data.materials.new(name);m.use_nodes=True
        t=m.node_tree;t.nodes.clear()
        e=t.nodes.new("ShaderNodeEmission");e.inputs["Color"].default_value=color
        e.inputs["Strength"].default_value=1
        o=t.nodes.new("ShaderNodeOutputMaterial");t.links.new(e.outputs[0],o.inputs["Surface"])
        return m
    def word(self,body,material):
        d=bpy.data.curves.new("Speech glyphs "+body,"FONT")
        d.body=body;d.font=self.font;d.align_x="LEFT";d.align_y="BOTTOM_BASELINE"
        d.size=1;d.resolution_u=16;d.extrude=0
        o=bpy.data.objects.new("Speech "+body,d);self.scene.collection.objects.link(o)
        d.materials.append(material)
        return o
    def projected_bounds(self,obj):
        return [world_to_camera_view(self.source,self.camera,obj.matrix_world@Vector(v)) for v in obj.bound_box]
    def render(self,frame,actor):
        c=self.cue
        assert c["start"]<=frame<c["end"]
        bpy.context.view_layer.update()
        pts=self.projected_bounds(actor.head)
        assert min(p.z for p in pts)>0
        center=sum(p.x for p in pts)/len(pts)
        top=max(p.y for p in pts)
        assert .02<center<.98 and 0<top<.83,(frame,"speaker outside usable shot",center,top)
        # Keep the local dialogue above any existing founder identifier.
        for o in actor.root.children_recursive:
            if o.name.startswith("Founder identifier") and not o.hide_render:
                q=self.projected_bounds(o)
                if min(v.z for v in q)>0:top=max(top,max(v.y for v in q))
        cx=self.x0+self.W*center
        margin=.047*self.W
        left=max(self.x0+margin,min(self.x0+self.W-margin-self.width,cx-self.width/2))
        bottom=self.y0+self.H*(top+.023)
        baseline=bottom-self.min_y
        assert baseline+self.max_y<self.y0+.81*self.H,(frame,"speech overlaps top titles",top)
        shown=min(len(self.words),1+(frame-c["start"])//4)
        x=left
        for i,((obj,shadow),m) in enumerate(zip(self.words,self.metrics)):
            pos=(x-m[0]*self.sx,baseline,.03)
            obj.scale=(self.sx,self.sy,self.sy);obj.location=pos
            shadow.scale=obj.scale;shadow.location=(pos[0]+.0014*self.W,pos[1]-.0016*self.H,0)
            obj.hide_render=shadow.hide_render=i>=shown
            x+=(m[1]-m[0])*self.sx+self.gap
        receipt={"frame":frame,"words_visible":shown,"head_center_x":center,
                 "anchor_top_y":top,"left_x":(left-self.x0)/self.W,
                 "text_bottom_y":(bottom-self.y0)/self.H,
                 "width_fraction":self.width/self.W}
        # Check every source frame before a full render, but render only the
        # real reference comparison frame for each cue in the layout gate.
        if self.layout_gate and frame!=c["preview_frame"]:
            self.receipts.append(receipt)
            return
        self.scene.frame_set(frame)
        file=self.out/("speech_%04d.png"%frame)
        self.scene.render.filepath=str(file.resolve())
        # Render only the isolated text scene; keep the original scene active
        # for the next state(frame) evaluation.
        old=bpy.context.window.scene if bpy.context.window else None
        try:
            if bpy.context.window:bpy.context.window.scene=self.scene
            self.scene.view_layers[0].update()
            bpy.ops.render.render(write_still=True,scene=self.scene.name)
        finally:
            if old is not None:bpy.context.window.scene=old
        assert file.is_file() and file.stat().st_size>1000
        receipt.update(file=file.name,sha256=hashlib.sha256(file.read_bytes()).hexdigest())
        self.receipts.append(receipt)
    def finish(self):
        r={"status":"BLENDER_DIALOGUE_LAYOUT_GATE_WITH_REAL_SAMPLE" if self.layout_gate else "BLENDER_TRANSPARENT_SPEECH_LAYER_QA_ONLY","scene":self.cue["scene"],
           "cue":self.cue,"font":self.font_path,"frame_count":len(self.receipts),"frames":self.receipts}
        (self.out/"dialogue_receipt.json").write_text(json.dumps(r,indent=2)+"\n")
