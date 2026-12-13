"""BD02 R04 only: shorter, fixed-length typing arms + source-matched speech.
All visible geometry/text are native Blender. R03 full renderer is untouched."""
import os,math,hashlib
from pathlib import Path
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
from stickman import rounded_path,joint
from models import *
from math import sin,cos,pi
ARM_UPPER=.205
ARM_FORE=.190
FONT_HASH="a4ba3a92350ebb031da0cb47630ac49eb265082ca1bc0450442f4a83ab947cab"
def smooth01(v):
    q=max(0.,min(1.,v));return q*q*(3-2*q)
class DeskContact:
    def __init__(self,actor,station):
        self.actor=actor
        self.keys={}
        self.root=station
        # Existing original keyboard: use the actual mesh key centers.
        for side,wx in (("L",.106),("R",-.122)):
            k=min((o for o in station.children if o.name.startswith("Keyboard key")),
                  key=lambda o:abs(o.location.x-wx)+abs(o.location.y+.50))
            assert abs(k.location.x-wx)<.002 and abs(k.location.y+.50)<.002,(side,k.location)
            self.keys[side]=(k,k.location.copy())
    def pose(self,t,frame):
        a=self.actor
        # Original 0.421 trunk length and head size kept. Raise the seat to
        # put the elbow at keyboard height rather than reaching upward.
        hip=Vector((0.,0.,.641))
        talk=smooth01((frame-111)/8)*(1-smooth01((frame-162)/8))
        talk+=smooth01((frame-174)/6)*(1-smooth01((frame-202)/6))
        nod=.012*talk*sin(t*8.0)
        shoulder=hip+Vector((0.,-.071,.421))
        middle=hip.lerp(shoulder,.54)+Vector((0,.014,0))
        neck=shoulder+Vector((0,-.015-.5*nod,.146))
        a.head.location=neck+Vector((0,-.014-nod,.119))
        a.trunk.set(rounded_path([hip,middle,shoulder,neck],.09))
        a.controls["hip"].location=hip;a.controls["shoulder"].location=shoulder
        bpy.context.view_layer.update()
        report={"frame":frame,"upper_arm_target":ARM_UPPER,"forearm_target":ARM_FORE,"arm_reduction_pct":100*(1-(ARM_UPPER+ARM_FORE)/(.266+.251)),"hands":[],"feet":[]}
        for side,sg in (("L",-1),("R",1)):
            h=hip+Vector((sg*.010,0,0))
            wanted=Vector((sg*.105,-.265,.037))
            knee,ankle=joint(h,wanted,.355,.375,(sg*.11,-1,.02))
            toe=ankle+Vector((sg*.015,-.108,-.015))
            a.legs[side].set(rounded_path([h,knee,ankle,toe],.056))
            a.controls["ankle"+side].location=ankle
            assert (ankle-wanted).length<.001
            report["feet"].append({"side":side,"floor_gap":float(toe.z-a.legs[side].radius),"ankle_error":float((ankle-wanted).length)})
            k,rest=self.keys[side]
            # Alternating small taps on actual keycaps. No horizontal wrist drift.
            q=.5+.5*cos(t*math.tau*2.4+(0 if sg<0 else pi))
            press=smooth01((q-.12)/.58)
            lift=.014*(1-press)
            k.location.z=rest.z-.005*press
            key_center=self.root.matrix_world@k.location
            key_top=key_center.z+.0105
            radius=a.arms[side].radius
            desired_world=Vector((key_center.x,key_center.y,key_top+radius+lift))
            target=a.root.matrix_world.inverted()@desired_world
            sh=shoulder+Vector((sg*.012,0,0))
            elbow,wrist=joint(sh,target,ARM_UPPER,ARM_FORE,(sg*.30,.9,-.22))
            assert (wrist-target).length<.0005,(side,frame,wrist,target)
            assert abs((elbow-sh).length-ARM_UPPER)<.00001
            assert abs((wrist-elbow).length-ARM_FORE)<.00001
            a.arms[side].set(rounded_path([sh,elbow,wrist],.045))
            a.controls["wrist"+side].location=wrist
            ew=a.root.matrix_world@elbow;ww=a.root.matrix_world@wrist
            # Check the forearm at the front of the keyboard base (y=-.555).
            front=-.555+self.root.location.y
            clearance=None
            if ew.y<front<ww.y:
                tedge=(front-ew.y)/(ww.y-ew.y)
                clearance=float(ew.lerp(ww,tedge).z-radius-(.944+.052/2))
                assert clearance>-.001,(frame,side,"keyboard edge",clearance)
            report["hands"].append({"side":side,"upper":float((elbow-sh).length),"forearm":float((wrist-elbow).length),"target_error":float((wrist-target).length),"key_gap":float(ww.z-radius-key_top),"keyboard_base_edge_clearance":clearance})
        return report
class Speech:
    """EP03 R07 visual grammar: Anton, stable-centered glyph reveal, red emphasis.
    Scripted dramatic text, not a historical quotation."""
    def __init__(self,cam):
        self.cam=cam
        path=Path(os.environ["MUSK_SPEECH_FONT"])
        assert hashlib.sha256(path.read_bytes()).hexdigest()==FONT_HASH
        self.font=bpy.data.fonts.load(str(path),check_existing=True)
        self.materials=[]
        for name,col in [("Speech white",(1.,1.,1.)),("Speech red",(.72,.018,.033))]:
            m=bpy.data.materials.new(name);m.use_nodes=True
            n=m.node_tree.nodes;n.clear();l=m.node_tree.links
            tr=n.new("ShaderNodeBsdfTransparent")
            em=n.new("ShaderNodeEmission");em.inputs["Color"].default_value=(*col,1);em.inputs["Strength"].default_value=1.6
            mix=n.new("ShaderNodeMixShader");l.new(tr.outputs[0],mix.inputs[1]);l.new(em.outputs[0],mix.inputs[2])
            out=n.new("ShaderNodeOutputMaterial");l.new(mix.outputs[0],out.inputs["Surface"])
            self.materials.append((m,mix))
        self.rows=[]
        self.cues=[(111,166,"I CAN BUILD IT.","BUILD IT."),(174,205,"IT WORKS!","WORKS!")]
        for start,end,line,emphasis in self.cues:
            begin=line.index(emphasis);glyphs=[]
            for i,ch in enumerate(line):
                if ch==" ":
                    glyphs.append((None,.24));continue
                curve=bpy.data.curves.new("BD02 speech "+str(start)+" glyph "+str(i),"FONT")
                curve.body=ch;curve.font=self.font;curve.align_x="CENTER";curve.align_y="CENTER"
                curve.size=1.;curve.extrude=0.;curve.resolution_u=16
                obj=bpy.data.objects.new(curve.name,curve);S.collection.objects.link(obj)
                obj.parent=cam;obj.rotation_euler=(0,0,0);obj.location=(0,0,-2.8)
                obj.data.materials.append(self.materials[int(i>=begin)][0])
                for prop in ("visible_diffuse","visible_glossy","visible_transmission","visible_volume_scatter","visible_shadow"):
                    if hasattr(obj,prop):setattr(obj,prop,False)
                bpy.context.view_layer.update()
                glyphs.append((obj,max(.12,float(obj.dimensions.x))))
                obj.hide_render=True
            self.rows.append(glyphs)
    def update(self,actor,frame):
        plane=2.8
        height=plane*self.cam.data.sensor_height/self.cam.data.lens
        width=height*9/16
        bpy.context.view_layer.update()
        head=actor.root.matrix_world@actor.head.location
        p=world_to_camera_view(S,self.cam,head+Vector((0,0,.19)))
        # Anchor to speaking actor, not global subtitles, and stay left of CRT.
        cx=max(.17,min(.36,float(p.x)-.065))
        cy=max(.44,min(.73,float(p.y)+.032))
        current=None
        for (start,end,line,emphasis),glyphs in zip(self.cues,self.rows):
            on=start<=frame<end
            alpha=min(smooth01((frame-start+1)/3),smooth01((end-frame)/4)) if on else 0
            visible=min(len(line),math.ceil(len(line)*min(1.,(frame-start+1)/5.4))) if on else 0
            if on:
                current={"text":line,"frame":frame,"visible":visible,"alpha":alpha,"anchor":[cx,cy],"dramatized":True}
                for _,mix in self.materials:mix.inputs[0].default_value=alpha
            nominal=height*.030
            tracking=width*.0026
            total=sum(w for _,w in glyphs)*nominal+tracking*(len(glyphs)-1)
            size=nominal*min(1.,width*.34/max(total,.0001))
            total=sum(w for _,w in glyphs)*size+tracking*(len(glyphs)-1)
            left=(cx-.5)*width-total/2
            for i,(o,w) in enumerate(glyphs):
                advance=w*size
                if o:
                    o.data.size=size
                    o.location=(left+advance/2,(cy-.5)*height,-plane)
                    o.hide_render=not(on and i<visible and alpha>0)
                left+=advance+tracking
        return current
