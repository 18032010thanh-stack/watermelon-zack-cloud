"""R03 editorial launch VFX: deterministic, continuous tapered vapor,
localized light and soft expanding ground smoke. No simulation cache.
"""
from models import *
from models import Plume as LegacyPlume
def fog_material(n,density,scale):
    m=bpy.data.materials.new(n);m.use_nodes=True;t=m.node_tree;t.nodes.clear()
    tc=t.nodes.new("ShaderNodeTexCoord")
    dist=t.nodes.new("ShaderNodeVectorMath");dist.operation="DISTANCE"
    dist.inputs[1].default_value=(.5,.5,.5);t.links.new(tc.outputs["Generated"],dist.inputs[0])
    edge=t.nodes.new("ShaderNodeMapRange");edge.inputs["From Min"].default_value=.05;edge.inputs["From Max"].default_value=.50
    edge.inputs["To Min"].default_value=density;edge.inputs["To Max"].default_value=0
    t.links.new(dist.outputs["Value"],edge.inputs[0])
    noise=t.nodes.new("ShaderNodeTexNoise");noise.inputs["Scale"].default_value=scale;noise.inputs["Detail"].default_value=3.0
    t.links.new(tc.outputs["Generated"],noise.inputs["Vector"])
    contrast=t.nodes.new("ShaderNodeMapRange");contrast.inputs["From Min"].default_value=.22;contrast.inputs["From Max"].default_value=.72
    contrast.inputs["To Min"].default_value=.12;contrast.inputs["To Max"].default_value=1.45;t.links.new(noise.outputs["Fac"],contrast.inputs[0])
    mul=t.nodes.new("ShaderNodeMath");mul.operation="MULTIPLY";t.links.new(edge.outputs[0],mul.inputs[0]);t.links.new(contrast.outputs[0],mul.inputs[1])
    fade=t.nodes.new("ShaderNodeMath");fade.name="R03 Density fade";fade.operation="MULTIPLY";fade.inputs[1].default_value=1.0;t.links.new(mul.outputs[0],fade.inputs[0])
    pv=t.nodes.new("ShaderNodeVolumePrincipled");pv.inputs["Color"].default_value=(.60,.63,.68,1);t.links.new(fade.outputs[0],pv.inputs["Density"])
    out=t.nodes.new("ShaderNodeOutputMaterial");t.links.new(pv.outputs[0],out.inputs["Volume"])
    return m
class Plume(LegacyPlume):
    def __init__(self,vehicle):
        super().__init__(vehicle)
        self.trail.hide_render=True
        self.trail.name="Legacy trail (disabled)"
        # Overlapping, long soft volumes trace a gently curving trajectory;
        # they avoid the hard uniform gray cylinder seen in the old shot.
        self.wisps=[]
        material=fog_material("Soft expanding exhaust",2.05,5.3)
        for i in range(9):
            self.wisps.append(sphere("Soft exhaust segment "+str(i),(0,0,-30),1,material,segments=16))
        ground=fog_material("Ground vapor diffusion",2.9,4.6)
        self.ground_material=ground
        for o in self.smoke:
            o.data.materials.clear();o.data.materials.append(ground)
    def state(self,on,age,ground,trail=False,strength=1,settle=0):
        super().state(on,age,ground,trail,strength)
        fade=1-smooth(settle)
        self.ground_material.node_tree.nodes["R03 Density fade"].inputs[1].default_value=fade
        self.trail.hide_render=True
        v=self.v.root.location
        # Keep exhaust visible below engine, but never through the pad.
        altitude=max(0,float(v.z)-.30)
        s=max(.11,min(strength,altitude/3.6+.15))
        self.outer.scale.z=s*(.96+.06*sin(age*19))
        self.inner.scale.z=min(strength,altitude/2.3+.19)
        self.light.data.energy=(1800+850*min(1,altitude))*strength if on else 0
        for i,o in enumerate(self.smoke):
            q=age-i*.085
            if q<=0 or fade<.025:o.hide_render=True;continue
            o.hide_render=False
            r=.40+.30*min(q,4)
            drift=.25+min(4.2,q*1.25)
            theta=i*2.399
            o.location=(ground[0]+cos(theta)*drift,ground[1]+sin(theta)*drift*.78,.31+.16*min(q,3.8))
            o.scale=(r*1.55,r*(1.1+.17*sin(i)),r*.69)
        span=max(0,altitude-.7)
        for i,o in enumerate(self.wisps):
            o.hide_render=not trail or span<1.25
            if o.hide_render:continue
            q=(i+.5)/len(self.wisps)
            zz=.48+span*q
            rr=self.v.r*(.85-.46*q)
            # Smooth centerline, gentle flow in the lower older vapor.
            xx=ground[0]+(v.x-ground[0])*q+.19*(1-q)*sin(4*q+age*.6)
            yy=ground[1]+.11*(1-q)*cos(q*6+age*.4)
            o.location=(xx,yy,zz);o.scale=(rr,rr*.90,max(.34,span/len(self.wisps)*.83))
def launch_context(x=0,y=4.5):
    # Small actual-function props build a more convincing pad, not random scatter.
    for side in (-1,1):
        xx=x+side*3.7
        cube("Pad concrete service barrier",(xx,y-1.5,.23),(.58,1.20,.46),steel,.045)
        for j in range(3):
            cube("Barrier warning stripe",(xx,y-2.105,.11+j*.13),(.44,.022,.068),amber,.003)
        rod("Power cable rail",(xx,y-1.4,.09),(xx,y+2.4,.09),.026,black)
        pole=rod("Pad practical mast",(xx,y+.8,0),(xx,y+.8,3.0),.038,steel)
        cube("Directional task lamp",(xx,y+.76,3.0),(.42,.17,.12),lit,.02)
        area("Warm launch deck practical",(xx,y+.5,2.9),(x,y,.3),115,(1,.65,.33),1.4)
    for i in range(3):
        q=x-1.8+.46*i
        cube("Launch gantry service crate",(q,y+2.5,.25),(.38,.5,.50),steel,.035)
        cube("Crate safety marking",(q,y+2.24,.32),(.22,.012,.075),amber)
