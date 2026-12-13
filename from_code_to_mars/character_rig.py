"""Editable stickman armature for production scenes.
Original procedural geometry; no external assets. Blender 5.x.
The four IK controls are non-deforming bones; root controls travel.
Rig must be visually tested in scene before release.
"""
import bpy
from mathutils import Vector
from math import pi

def create_stickman(name, location=(0,0,0), stature=1.0, material=None):
    if material is None:
        material=bpy.data.materials.new(name+"_white")
        material.diffuse_color=(.92,.93,.96,1)
        material.use_nodes=True
        shader=material.node_tree.nodes.get("Principled BSDF")
        shader.inputs["Base Color"].default_value=(.92,.93,.96,1)
        shader.inputs["Roughness"].default_value=.34
    arm=bpy.data.armatures.new(name+"_skeleton")
    rig=bpy.data.objects.new(name+"_RIG",arm)
    bpy.context.collection.objects.link(rig)
    bpy.ops.object.select_all(action="DESELECT")
    rig.select_set(True);bpy.context.view_layer.objects.active=rig
    bpy.ops.object.mode_set(mode="EDIT")
    bones={}
    def bone(n,h,t,parent=None,deform=True):
        b=arm.edit_bones.new(n)
        b.head=Vector(h);b.tail=Vector(t);b.use_deform=deform
        if parent:b.parent=bones[parent]
        bones[n]=b
        return b
    bone("root",(0,0,0),(0,0,.25),None,False)
    bone("pelvis",(0,0,.77),(0,0,.88),"root")
    bone("spine",(0,0,.88),(0,0,1.30),"pelvis")
    bone("neck",(0,0,1.30),(0,0,1.43),"spine")
    bone("head",(0,0,1.43),(0,0,1.68),"neck")
    for side,sign in (("L",-1),("R",1)):
        hip=(sign*.085,0,.80);knee=(sign*.13,-.035,.43);ankle=(sign*.15,0,.085)
        shoulder=(sign*.07,0,1.27);elbow=(sign*.245,-.04,1.05);wrist=(sign*.36,-.07,.85)
        bone("thigh."+side,hip,knee,"pelvis")
        bone("shin."+side,knee,ankle,"thigh."+side)
        bone("foot."+side,ankle,(sign*.15,-.16,.065),"shin."+side)
        bone("upper_arm."+side,shoulder,elbow,"spine")
        bone("forearm."+side,elbow,wrist,"upper_arm."+side)
        bone("hand."+side,wrist,(sign*.39,-.10,.79),"forearm."+side)
        for label,pos in (("foot_ik",ankle),("hand_ik",wrist),("knee_pole",(sign*.22,-.85,.45)),("elbow_pole",(sign*.55,.55,1.1))):
            bone(label+"."+side,pos,Vector(pos)+Vector((0,0,.16)),"root",False)
    rest={n:(b.head.copy(),b.tail.copy(),b.matrix.copy()) for n,b in bones.items()}
    bpy.ops.object.mode_set(mode="OBJECT")
    rig.show_in_front=True;rig.display_type="WIRE"
    for side in ("L","R"):
        for limb,ctrl,pole in (("shin","foot_ik","knee_pole"),("forearm","hand_ik","elbow_pole")):
            c=rig.pose.bones[limb+"."+side].constraints.new("IK")
            c.name="Two-segment IK";c.target=rig;c.subtarget=ctrl+"."+side
            c.pole_target=rig;c.pole_subtarget=pole+"."+side
            c.chain_count=2;c.use_stretch=False
            c.pole_angle=0
            rig.pose.bones[limb+"."+side].ik_stretch=0
    def bind(obj,bone_name):
        obj.name=name+"_"+obj.name
        obj.data.materials.append(material)
        vg=obj.vertex_groups.new(name=bone_name)
        vg.add(list(range(len(obj.data.vertices))),1.0,"REPLACE")
        mod=obj.modifiers.new("Rigid articulated deformation","ARMATURE")
        mod.object=rig;mod.use_deform_preserve_volume=True
        obj.parent=rig
        for f in obj.data.polygons:f.use_smooth=True
        return obj
    def capsule(bone_name,r):
        h,t,_=rest[bone_name];d=t-h
        bpy.ops.mesh.primitive_cylinder_add(vertices=16,radius=r,depth=max(.015,d.length),location=(h+t)/2)
        o=bpy.context.object;o.name=bone_name;o.rotation_euler=d.to_track_quat("Z","Y").to_euler()
        bevel=o.modifiers.new("Rounded silhouette","BEVEL");bevel.width=r*.35;bevel.segments=3
        bind(o,bone_name)
        for loc,suffix in ((h,"joint"),):
            bpy.ops.mesh.primitive_uv_sphere_add(segments=16,ring_count=8,radius=r*1.05,location=loc)
            bpy.context.object.name=bone_name+"_"+suffix;bind(bpy.context.object,bone_name)
    for n in ("pelvis","spine","neck"):capsule(n,.039)
    for side in ("L","R"):
        for n,r in (("thigh",.034),("shin",.031),("foot",.047),("upper_arm",.030),("forearm",.027),("hand",.031)):
            capsule(n+"."+side,r)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32,ring_count=16,radius=.145,location=(0,0,1.57))
    bpy.context.object.name="head";bind(bpy.context.object,"head")
    rig.location=location;rig.scale=(stature,)*3
    rig["rig_status"]="EDITABLE_IK_REQUIRES_VISUAL_VALIDATION"
    bpy.context.view_layer.update()
    return rig

def control_at(rig,control,target,frame=None):
    """Set a nondeforming IK control in armature-local coordinates."""
    pb=rig.pose.bones[control]
    if pb.bone.use_deform:raise ValueError("Expected an IK control, not a deform bone")
    m=pb.matrix.copy();m.translation=Vector(target);pb.matrix=m
    if frame is not None:
        pb.keyframe_insert("location",frame=frame)
    bpy.context.view_layer.update()

def set_pose(rig,pose,frame=None):
    for name,target in pose.items():control_at(rig,name,target,frame)

POSES={
 "watch":{"foot_ik.L":(-.16,0,.085),"foot_ik.R":(.17,.035,.085),"hand_ik.L":(-.28,-.06,.89),"hand_ik.R":(.43,-.15,1.34)},
 "typing":{"hand_ik.L":(-.18,-.42,.97),"hand_ik.R":(.18,-.42,.97)},
 "celebrate":{"hand_ik.L":(-.33,-.08,1.64),"hand_ik.R":(.33,-.08,1.64)},
 "inspect":{"hand_ik.L":(-.28,-.20,1.08),"hand_ik.R":(.29,-.28,1.13)},
}
