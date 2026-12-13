"""Native Blender procedural FX adapter for the pinned EP01 renderer.

Only commands explicitly tagged cloud_fx are changed. All other geometry,
material creation, camera, layering and text still use the original backend.
No imported texture, reference pixel or image-generation dependency.
"""
import math
from render import BlenderCanvas
from canvas import rgb
from render import srgb_to_linear

class NativeFXCanvas(BlenderCanvas):
    def build(self,canvas):
        super().build(canvas)
        glows=[(rank,cmd) for rank,(_,cmd) in enumerate(canvas.sorted()) if cmd["kind"]=="glow"]
        assert len(glows)==len(self.materials),("glow material mapping changed",len(glows),len(self.materials))
        for (rank,cmd),mat in zip(glows,self.materials):
            if not cmd.get("cloud_fx"):continue
            self._cloud_shader(mat,cmd,rank*.0002)

    def _cloud_shader(self,mat,cmd,z):
        # Procedural density and shaded billows evaluated by Blender Cycles.
        # Work in normalized local coordinates, independent of output size.
        ns=mat.node_tree.nodes;ns.clear();lk=mat.node_tree.links
        def node(kind):return ns.new(kind)
        def mathnode(op,a,b=None,clamp=False):
            n=node("ShaderNodeMath");n.operation=op;n.use_clamp=clamp
            for i,v in enumerate((a,b)):
                if v is None:continue
                if isinstance(v,(float,int)):n.inputs[i].default_value=v
                else:lk.new(v,n.inputs[i])
            return n.outputs[0]
        pos=node("ShaderNodeNewGeometry")
        off=node("ShaderNodeVectorMath");off.operation="SUBTRACT"
        lk.new(pos.outputs["Position"],off.inputs[0])
        off.inputs[1].default_value=((cmd["x"]-540)*.01,(960-cmd["y"])*.01,z)
        norm=node("ShaderNodeVectorMath");norm.operation="SCALE"
        lk.new(off.outputs["Vector"],norm.inputs[0])
        norm.inputs["Scale"].default_value=1/max(.001,cmd["radius"]*.01)
        local=norm.outputs["Vector"]
        length=node("ShaderNodeVectorMath");length.operation="LENGTH";lk.new(local,length.inputs[0])
        seed=node("ShaderNodeVectorMath");seed.operation="ADD";lk.new(local,seed.inputs[0])
        phase=float(cmd.get("cloud_seed",0))
        seed.inputs[1].default_value=(phase*.071,phase*.039,phase*.113)
        coarse=node("ShaderNodeTexNoise");coarse.noise_dimensions="3D"
        coarse.inputs["Scale"].default_value=3.4
        coarse.inputs["Detail"].default_value=2.4
        coarse.inputs["Roughness"].default_value=.62
        lk.new(seed.outputs["Vector"],coarse.inputs["Vector"])
        fine=node("ShaderNodeTexNoise");fine.noise_dimensions="3D"
        fine.inputs["Scale"].default_value=9.3;fine.inputs["Detail"].default_value=1.6
        fine.inputs["Roughness"].default_value=.63;lk.new(seed.outputs["Vector"],fine.inputs["Vector"])
        # A noisy radial boundary, with a smooth 28% transition zone. The
        # circular quad is invisible outside the cloud, including its corners.
        edge=mathnode("ADD",.68,mathnode("MULTIPLY",coarse.outputs["Fac"],.30))
        d=mathnode("SUBTRACT",edge,length.outputs["Value"])
        alpha=mathnode("MULTIPLY",d,3.6,True)
        alpha=mathnode("MULTIPLY",alpha,alpha)
        density=mathnode("ADD",.60,mathnode("MULTIPLY",fine.outputs["Fac"],.40))
        alpha=mathnode("MULTIPLY",alpha,density)
        alpha=mathnode("MULTIPLY",alpha,cmd["opacity"],True)
        # Coarse noise plus vertical shading: darker occluded lower lobes,
        # brighter upper faces. No physical volume simulation is necessary.
        sep=node("ShaderNodeSeparateXYZ");lk.new(local,sep.inputs[0])
        light=mathnode("ADD",mathnode("MULTIPLY",coarse.outputs["Fac"],.76),mathnode("MULTIPLY",sep.outputs["Y"],.14))
        light=mathnode("ADD",light,.13,True)
        col=[srgb_to_linear(v) for v in rgb(cmd["color"])]
        ramp=node("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position=.06
        ramp.color_ramp.elements[0].color=(*(v*.29 for v in col),1)
        ramp.color_ramp.elements[1].position=.94
        ramp.color_ramp.elements[1].color=(*(min(1,v*1.14) for v in col),1)
        lk.new(light,ramp.inputs["Fac"])
        em=node("ShaderNodeEmission");lk.new(ramp.outputs["Color"],em.inputs["Color"])
        em.inputs["Strength"].default_value=1
        tr=node("ShaderNodeBsdfTransparent");mix=node("ShaderNodeMixShader")
        lk.new(alpha,mix.inputs[0]);lk.new(tr.outputs[0],mix.inputs[1]);lk.new(em.outputs[0],mix.inputs[2])
        out=node("ShaderNodeOutputMaterial");lk.new(mix.outputs[0],out.inputs["Surface"])
