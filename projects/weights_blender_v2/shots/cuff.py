"""C01 wrist close-up, conformed source frames [308, 387).

Authored Blender mesh/curve/text geometry only. The remaining C01 cuts need
their own stadium/diagram scenes and are intentionally not substituted here.
"""
from __future__ import annotations
import math
import random
from array import array
import bpy
from mathutils import Vector
from assets import rig_helpers as H

FIRST, END = 308, 387


def clamp(x): return max(0.,min(1.,x))
def ease(x):
    x=clamp(x);return x*x*(3-2*x)
def interp(a,b,t): return a+(b-a)*t
def sample(keys,frame):
    if frame<=keys[0][0]:return keys[0][1:]
    for a,b in zip(keys,keys[1:]):
        if frame<=b[0]:
            u=(frame-a[0])/(b[0]-a[0]);return tuple(interp(x,y,u) for x,y in zip(a[1:],b[1:]))
    return keys[-1][1:]


def ring_half(name,parent,start,end,metal,inside):
    """A real thick half-cylinder; its local hinge is at x=+outer radius."""
    ro,ri,height,n=1.03,.735,1.45,64
    verts=[]
    for r,z in [(ro,-height/2),(ro,height/2),(ri,-height/2),(ri,height/2)]:
        verts += [(r*math.cos(start+(end-start)*i/n)-ro,r*math.sin(start+(end-start)*i/n),z) for i in range(n+1)]
    stride=n+1;faces=[];mats=[]
    for i in range(n):
        faces += [(i,i+1,stride+i+1,stride+i),
                  (2*stride+i,3*stride+i,3*stride+i+1,2*stride+i+1),
                  (i,2*stride+i,2*stride+i+1,i+1),
                  (stride+i,stride+i+1,3*stride+i+1,3*stride+i)]
        mats += [0,1,0,0]
    faces += [(0,stride,3*stride,2*stride),(n,2*stride+n,3*stride+n,stride+n)]
    mats += [0,0]
    obj=H.mesh_object(name,verts,faces,metal,parent);obj.data.materials.append(inside)
    for poly,mi in zip(obj.data.polygons,mats):poly.material_index=mi;poly.use_smooth=True
    bevel=obj.modifiers.new('Machined rounded cuff edges','BEVEL');bevel.width=.027;bevel.segments=3
    bpy.context.view_layer.objects.active=obj;bpy.ops.object.modifier_apply(modifier=bevel.name)
    H.shell(obj,.012)
    # Dark authored edge curves retain the graphic linework in oblique close-ups.
    ink=H.material('Cuff edge ink','#211e2b')
    for r in [ro,ri]:
        for z in [-height/2,height/2]:
            points=[(r*math.cos(start+(end-start)*i/30)-ro,r*math.sin(start+(end-start)*i/30),z) for i in range(31)]
            H.stroke(name+' rim',points,ink,parent,.009)
    return obj


def surface_point(x,z,r=1.045):
    return Vector((x-1.03,-math.sqrt(max(.01,r*r-x*x)),z))


def chamfer_rectangle(left,right,bottom,top,c):
    return [(left+c,bottom),(right-c,bottom),(right,bottom+c),(right,top-c),
            (right-c,top),(left+c,top),(left,top-c),(left,bottom+c)]


def glyph_paths(char):
    """Blocky chamfered stamped lettering, authored curves rather than a font."""
    if char=='0':
        return [chamfer_rectangle(-.12,.12,-.215,.215,.052),list(reversed(chamfer_rectangle(-.054,.054,-.14,.14,.025)))]
    if char=='1':
        return [[(-.073,-.215),(.074,-.215),(.074,-.15),(.031,-.15),(.031,.215),(-.033,.215),(-.10,.154),(-.10,.073),(-.033,.123),(-.033,-.15),(-.073,-.15)]]
    if char=='L':
        return [[(-.09,-.215),(.11,-.215),(.11,-.142),(-.02,-.142),(-.02,.215),(-.09,.215)]]
    if char=='B':
        outer=[(-.10,-.215),(.058,-.215),(.12,-.155),(.12,-.06),(.075,0),(.12,.06),(.12,.155),(.058,.215),(-.10,.215)]
        return [outer,list(reversed(chamfer_rectangle(-.028,.052,-.14,-.04,.018))),list(reversed(chamfer_rectangle(-.028,.052,.04,.14,.018)))]
    raise ValueError(char)


def label(front,metal_text):
    # Text is extruded geometry, wrapped across the actual cuff curvature.
    chars='1000 LB';positions=[-.70,-.45,-.18,.09,.32,.48,.72]
    for i,(char,x) in enumerate(zip(chars,positions)):
        if char==' ':continue
        c=bpy.data.curves.new('Cuff stamped label '+str(i),'CURVE');c.dimensions='2D';c.fill_mode='BOTH'
        c.extrude=.030;c.bevel_depth=.011;c.bevel_resolution=2;c.resolution_u=8
        for points in glyph_paths(char):
            spline=c.splines.new('POLY');spline.points.add(len(points)-1)
            for bp,(xx,yy) in zip(spline.points,points):bp.co=(xx,yy,0,1)
            spline.use_cyclic_u=True
        obj=bpy.data.objects.new('1000 LB '+str(i),c);bpy.context.collection.objects.link(obj)
        obj.parent=front;obj.location=surface_point(x,.12,1.055)
        angle=math.atan2(x,math.sqrt(1.055**2-x*x))
        obj.rotation_euler=(math.pi/2,0,angle);c.materials.append(metal_text)
        # Raised side walls carry a real dark metal material, giving the source
        # lettering its stamped relief instead of a flat printed appearance.
        bpy.context.view_layer.objects.active=obj
        obj.select_set(True);bpy.ops.object.convert(target='MESH');obj.select_set(False)
        side=H.material('Raised letter side shadow','#393247')
        highlight=H.material('Raised letter bevel highlight','#afb5c5')
        obj.data.materials.append(side);obj.data.materials.append(highlight)
        for p in obj.data.polygons:
            if abs(p.normal.z)<.72:p.material_index=1
            elif p.normal.y>.12:p.material_index=2
        # Extruded shadow plinth below each stamp has the down-right offset
        # visible in the reference, while retaining real wall thickness.
        base=obj.copy();base.data=obj.data.copy();base.name='Stamped letter dark base '+str(i)
        bpy.context.collection.objects.link(base);base.parent=front
        base.location=obj.location+Vector((.023,.025,-.032));base.data.materials.clear();base.data.materials.append(side)
        for poly in base.data.polygons:poly.material_index=0
    rust=H.material('Cuff reddish oxidation','#704d43')
    glint=H.material('Cuff bare steel scratches','#9ba6ae')
    rng=random.Random(1000308)
    for i in range(90):
        x=rng.uniform(-.91,.91);z=rng.uniform(-.64,.64);radius=rng.uniform(.006,.045)
        p=surface_point(x,z,1.045)
        points=[]
        for j in range(5):
            a=math.tau*j/5;s=radius*rng.uniform(.65,1.4)
            q=surface_point(x+math.cos(a)*s,z+math.sin(a)*s,1.047)
            points.append(tuple(q))
        H.patch('Authored rust '+str(i),points,rust,front)
    for i,(x,z,dx,dz) in enumerate([(-.65,.42,.26,.06),(-.82,-.18,.27,.05),(.16,-.46,.16,.49),(.77,.41,.10,-.25)]):
        pts=[tuple(surface_point(x,z,1.053)),tuple(surface_point(x+dx*.5,z+dz*.5,1.053)),tuple(surface_point(x+dx,z+dz,1.053))]
        H.stroke('Steel scoring '+str(i),pts,glint,front,.009)


def rear_details(rear,metal):
    """Small worn details remain authored surface geometry on the unlabelled half."""
    def point(x,z,r=1.043):return Vector((x-1.03,math.sqrt(max(.01,r*r-x*x)),z))
    rust=H.material('Rear cuff reddish wear','#76554b');scratch=H.material('Rear steel scoring','#a9b0b7')
    dark=H.material('Rear circular stamped mark','#42434b');rng=random.Random(1000386)
    for i in range(72):
        x=rng.uniform(-.94,.94);z=rng.uniform(-.66,.66);radius=rng.uniform(.004,.026)
        pts=[tuple(point(x+math.cos(j*math.tau/5)*radius*rng.uniform(.5,1.4),z+math.sin(j*math.tau/5)*radius*rng.uniform(.5,1.4))) for j in range(5)]
        H.patch('Rear oxidation '+str(i),pts,rust,rear)
    for i,(x,z,dx,dz) in enumerate([(-.6,.28,.25,-.48),(.1,-.45,.54,.17),(.55,.24,.14,.25)]):
        H.stroke('Rear diagonal scoring '+str(i),[tuple(point(x+dx*j/3,z+dz*j/3,1.049)) for j in range(4)],scratch,rear,.005)
    H.stroke('Rear circular maker mark',[tuple(point(-.33+.075*math.cos(j*math.tau/24),.31+.075*math.sin(j*math.tau/24),1.047)) for j in range(24)],dark,rear,.014,True)
    catch=H.box('Rear latch receiver',tuple(point(-1.037,-.041,1.07)),(.16,.09,.19),metal,rear,.015,.010)
    catch.rotation_euler.z=math.asin(1.037/1.07)
    H.box('Rear latch receiver slot',(-.002,.049,0),(.075,.015,.12),dark,catch,.004,.002)


def hand(name,parent,skin):
    root=H.empty(name,parent)
    distal=H.empty(name+' palm articulation',root)
    forearm=H.tube(name+' forearm',root,skin,(.63,.74,.83),.012)
    H.update_tube(forearm,(0,0,.10),(.01,.04,1.7),(-.12,.12,3.9))
    if name=='Wearing hand':
        # Flattened metacarpal volume, widening from wrist to knuckles; a palm
        # should not become a spherical fist when the fingers curl around a rim.
        sections=[(.03,.34,.18),(-.12,.40,.21),(-.35,.49,.245),(-.62,.55,.24),(-.84,.52,.22),(-1.02,.43,.18)]
        verts=[];around=32
        for zz,width,depth in sections:
            for j in range(around):
                a=math.tau*j/around;co,si=math.cos(a),math.sin(a)
                verts.append((width*math.copysign(abs(co)**.76,co),depth*math.copysign(abs(si)**.90,si),zz+.61))
        faces=[]
        for k in range(len(sections)-1):
            for j in range(around):faces.append((k*around+j,k*around+(j+1)%around,(k+1)*around+(j+1)%around,(k+1)*around+j))
        faces.extend([tuple(reversed(range(around))),tuple((len(sections)-1)*around+j for j in range(around))])
        palm=H.mesh_object(name+' palm',verts,[tuple(reversed(face)) for face in faces],skin,distal);palm.location=(0,-.01,-.61)
        for face in palm.data.polygons:face.use_smooth=True
        subdiv=palm.modifiers.new('Rounded metacarpal surface','SUBSURF');subdiv.levels=1;subdiv.render_levels=1
        palm_ink=H.shell(palm,.016)
        ink_subdiv=palm_ink.modifiers.new('Rounded ink metacarpal surface','SUBSURF');ink_subdiv.levels=1;ink_subdiv.render_levels=1
    else:
        palm=H.sphere(name+' palm',(0,-.01,-.61),(.59,.29,.61),skin,distal,.012,40,24)
    wrist=H.tube(name+' wrist',root,skin,(.62,.51,.49),.005)
    H.update_tube(wrist,(0,0,.22),(0,0,-.12),(0,0,-.51))
    fingers=[];nails=[]
    nailmat=H.material('Wearing nail pale lavender','#d1c5d7') if name=='Wearing hand' else H.material('Nail soft lavender','#aea6c3')
    for i,(x,length,radius) in enumerate([(-.39,.94,.15),(-.13,1.07,.166),(.15,.99,.16),(.38,.78,.135)]):
        tube=H.tube(name+' finger '+str(i),distal,skin,(radius,radius*.93,radius*.79),.010)
        nail=H.sphere(name+' nail '+str(i),(0,0,0),(radius*.58,.008,.11),nailmat,distal,.004,20,12)
        fingers.append({'tube':tube,'base':Vector((x,-.005,-.88)),'length':length,'radius':radius})
        nails.append(nail)
    thumb=H.tube(name+' thumb',distal,skin,(.22,.185,.145),.010)
    t_nail=H.sphere(name+' thumb nail',(0,0,0),(.10,.008,.13),nailmat,distal,.004,20,12)
    return {'root':root,'distal':distal,'palm':palm,'palm_ink':palm_ink if name=='Wearing hand' else None,'palm_base':[v.co.copy() for v in palm.data.vertices],'forearm':forearm,'wrist':wrist,'fingers':fingers,'nails':nails,'thumb':thumb,'thumb_nail':t_nail}


def rounded_finger(tube,a,b,c,pip=None):
    """Continuous rounded finger end; no separate spherical cap or visible seam."""
    if pip is None:H.update_tube(tube,a,b,c)
    else:
        points=list(map(Vector,(a,b,pip,c)));centers=[]
        for j in range(tube['count']):
            u=j/(tube['count']-1)*3;segment=min(2,int(u));t=u-segment
            left,right=points[segment:segment+2]
            m0=(points[min(segment+1,3)]-points[max(segment-1,0)])*.50
            m1=(points[min(segment+2,3)]-points[segment])*.50
            centers.append(H.hermite(left,right,m0,m1,t))
        for j,center in enumerate(centers):
            tangent=(centers[min(j+1,len(centers)-1)]-centers[max(0,j-1)]).normalized()
            ref=Vector((0,-1,0))
            if abs(tangent.dot(ref))>.92:ref=Vector((1,0,0))
            axis1=tangent.cross(ref).normalized();axis2=tangent.cross(axis1).normalized()
            u=j/(len(centers)-1);rr=tube['radii']
            radius=interp(rr[0],rr[1],u*2) if u<=.5 else interp(rr[1],rr[2],u*2-1)
            for i in range(tube['around']):
                angle=math.tau*i/tube['around'];direction=math.cos(angle)*axis1+math.sin(angle)*axis2;k=j*tube['around']+i
                tube['object'].data.vertices[k].co=center+direction*radius
                if tube['ink']:tube['ink'].data.vertices[k].co=center+direction*(radius+tube['thickness'])
    a,b,c=map(Vector,(a,b,c))
    count,around=tube['count'],tube['around']
    for j in range(count-3,count):
        indices=range(j*around,(j+1)*around)
        center=sum((tube['object'].data.vertices[k].co for k in indices),Vector())/around
        factor=[.93,.67,.04][j-(count-3)]
        for obj in (tube['object'],tube['ink']):
            if obj:
                for k in indices:obj.data.vertices[k].co=center+(obj.data.vertices[k].co-center)*factor
                obj.data.update()


def pose_hand(rig,closed,spread=0.,targets=None,curl_sign=-1,middles=None,pips=None,thumb_target=None,target_weight=1.,thumb_base=None):
    closed=clamp(closed)
    for i,f in enumerate(rig['fingers']):
        base=f['base'];length=f['length']
        bend=closed*1.35
        middle=base+Vector(((i-1.5)*spread*.025,curl_sign*math.sin(bend)*length*.47,-math.cos(bend)*length*.48))
        tip=middle+Vector(((i-1.5)*spread*.025,curl_sign*math.sin(bend*1.65)*length*.48,-math.cos(bend*1.65)*length*.48))
        if targets is not None:
            contact_tip=Vector(targets[i]);contact_middle=base.lerp(contact_tip,.48)+Vector((0,-.24,-.06))
            if middles is not None:contact_middle=Vector(middles[i])
            tip=tip.lerp(contact_tip,target_weight);middle=middle.lerp(contact_middle,target_weight)
        pip=middle.lerp(tip,.55).lerp(Vector(pips[i]),target_weight) if pips is not None else None
        rounded_finger(f['tube'],base,middle,tip,pip)
        direction=(tip-(pip if pip is not None else middle)).normalized()
        normal=Vector((0,-1,0))-direction*direction.dot(Vector((0,-1,0)))
        normal.normalize()
        rig['nails'][i].location=tip-direction*.14+normal*f['radius']*.79
        rig['nails'][i].rotation_euler=(math.atan2(-direction.y,direction.z),0,0)
    a=Vector((-.46,-.06,-.40))
    if thumb_base is not None:a=a.lerp(Vector(thumb_base),target_weight)
    b=Vector((-.73+closed*.08,-.12-closed*.24,-.69))
    c=Vector((-.69+closed*.36,-.16-closed*.38,-.98+closed*.04))
    if thumb_target is not None:
        b=b.lerp(Vector(thumb_target[0]),target_weight);c=c.lerp(Vector(thumb_target[1]),target_weight)
    rounded_finger(rig['thumb'],a,b,c)
    rig['thumb_nail'].location=c+Vector((0,-.12,.025))


def background():
    # Background primitives use direct mesh creation rather than repeated
    # bpy.ops scene rebuilds. The geometry and material shading remain real.
    def block(name,loc,size,mat,parent=None,bevel=0,outline=0):
        vv=[(x*size[0]/2,y*size[1]/2,z*size[2]/2) for x in (-1,1) for y in (-1,1) for z in (-1,1)]
        ff=[(0,2,6,4),(1,5,7,3),(0,4,5,1),(2,3,7,6),(0,1,3,2),(4,6,7,5)]
        obj=H.mesh_object(name,vv,ff,mat,parent);obj.location=loc;return obj
    crowd_meshes={}
    def blob(name,loc,size,mat,parent=None,*unused):
        key=mat.name
        if key not in crowd_meshes:
            vv=[(0,0,1),(0,0,-1)]
            for j in range(1,6):
                t=math.pi*j/6
                vv.extend((math.sin(t)*math.cos(i*math.tau/8),math.sin(t)*math.sin(i*math.tau/8),math.cos(t)) for i in range(8))
            ff=[(0,2+i,2+(i+1)%8) for i in range(8)]
            for j in range(4):
                ff.extend((2+j*8+i,2+(j+1)*8+i,2+(j+1)*8+(i+1)%8,2+j*8+(i+1)%8) for i in range(8))
            ff.extend((1,34+(i+1)%8,34+i) for i in range(8))
            mesh=bpy.data.meshes.new('Distant crowd shared '+key);mesh.from_pydata(vv,[],ff);mesh.materials.append(mat);mesh.update()
            for face in mesh.polygons:face.use_smooth=True
            crowd_meshes[key]=mesh
        obj=bpy.data.objects.new(name,crowd_meshes[key]);bpy.context.collection.objects.link(obj);obj.location=loc;obj.scale=size;obj.parent=parent;return obj
    # Physical grass/track geometry with procedural texture and photographic DOF.
    groundmat=bpy.data.materials.new('Cuff ground / procedural grass');groundmat.use_nodes=True
    n=groundmat.node_tree.nodes;l=groundmat.node_tree.links;n.clear()
    out=n.new('ShaderNodeOutputMaterial');em=n.new('ShaderNodeEmission');noise=n.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value=2.4;noise.inputs['Detail'].default_value=3.
    geom=n.new('ShaderNodeNewGeometry');l.new(geom.outputs['Position'],noise.inputs['Vector'])
    ramp=n.new('ShaderNodeValToRGB');ramp.color_ramp.elements[0].color=H.rgba('#4f8d2f');ramp.color_ramp.elements[1].color=H.rgba('#9bbe51')
    l.new(noise.outputs['Fac'],ramp.inputs[0]);l.new(ramp.outputs[0],em.inputs['Color']);l.new(em.outputs[0],out.inputs['Surface'])
    block('Grass field',(0,7,-1.9),(45,50,.12),groundmat,None,0,0)
    red=H.material('Track in cuff closeup','#8f3830')
    white=H.material('Track pale boundary','#f1e5b8')
    # The reference shows the rounded near corner of a stadium track. A
    # straight infinite diagonal incorrectly fills the distant field with red.
    boundary=[]
    for j in range(81):
        yy=-18+j*30/80;xx=1.94-.27*yy+.80*max(0,yy-2.3)**2
        boundary.append((xx,yy,-1.83))
    vertices=boundary+[(48,12,-1.83),(48,-18,-1.83)]
    H.mesh_object('Curved running track corner',vertices,[tuple(range(len(vertices)))],red)
    border=[]
    for a in boundary:border.extend([(a[0]-.11,a[1],-1.82),(a[0]+.11,a[1],-1.82)])
    H.mesh_object('Pale curved track border',border,[(2*i,2*i+1,2*i+3,2*i+2) for i in range(len(boundary)-1)],white)
    cream=H.material('Stadium cream concrete','#c4c2b5')
    equipment_face=H.material('Stadium cream equipment','#eadbb9')
    blue=H.material('Stadium equipment blue','#214a84')
    block('Far stadium wall',(0,14,-1.63),(35,.45,.35),cream,None,.05,0)
    for j in range(9):block('Bleacher tier '+str(j),(0,15+j*.65,-1.30+j*.55),(36,.75,.42),cream,None,.02,0)
    rng=random.Random(1000387);palette=['#627997','#b87d64','#c4b37a','#5c8b77','#8283ac','#c7c8b7']
    people_mats=[H.material('Distant stadium crowd '+str(i),c) for i,c in enumerate(palette)]
    for i in range(342):
        row=i%9;x=-16+(i//9)*.85+rng.uniform(-.12,.12);y=15+row*.65;z=-.98+row*.55
        blob('Distant crowd head '+str(i),(x,y,z),(.13,.11,.16),people_mats[i%len(people_mats)],None,0,8,6)
        blob('Distant crowd torso '+str(i),(x,y+.025,z-.27),(.21,.13,.22),people_mats[(i+2)%len(people_mats)],None,0,8,6)
    for i in range(38):block('Distant vertical bleacher post '+str(i),(-16+i*.87,14.65,.55),(.035,.04,4.0),cream,None,0,0)
    for i,(x,y) in enumerate([(4.2,8),(7,10),(10,11)]):
        block('Blue podium '+str(i),(x,y,-1.45),(2.3,1.4,.75),blue,None,.03,0)
        block('Cream podium face '+str(i),(x,y-.71,-1.45),(1.9,.025,.49),equipment_face,None,0,0)


def build_scene():
    scene=bpy.context.scene
    background()
    viewroot=H.empty('C01 camera-plane construction root')
    cuffroot=H.empty('Wrist cuff root',viewroot)
    wristroot=H.empty('Wrist and hand root',viewroot)
    skin=H.material('C01 skin','#b9b4d5','#8e84ad')
    # Soft frontal fill preserves the source's broad white finger pads after
    # the wrist turns away from the key light. This is procedural toon shading.
    sn=skin.node_tree.nodes;sl=skin.node_tree.links
    sr=next(n for n in sn if n.bl_idname=='ShaderNodeValToRGB')
    source_light=sr.inputs[0].links[0].from_socket
    fill=sn.new('ShaderNodeVectorMath');fill.operation='DOT_PRODUCT';fill.name='C01 camera fill direction'
    geometry=next(n for n in sn if n.bl_idname=='ShaderNodeNewGeometry')
    sl.new(geometry.outputs['Normal'],fill.inputs[0]);fill.inputs[1].default_value=(0,-.98,.18)
    fill_strength=sn.new('ShaderNodeMath');fill_strength.operation='MULTIPLY';fill_strength.name='C01 camera fill amount'
    sl.new(fill.outputs['Value'],fill_strength.inputs[0]);fill_strength.inputs[1].default_value=0
    combine=sn.new('ShaderNodeMath');combine.operation='MAXIMUM'
    sl.new(source_light,combine.inputs[0]);sl.new(fill_strength.outputs[0],combine.inputs[1]);sl.new(combine.outputs[0],sr.inputs[0])
    skin_emission=next(n for n in sn if n.bl_idname=='ShaderNodeEmission')
    object_info=sn.new('ShaderNodeObjectInfo');object_info.name='C01 local occlusion tint'
    tint=sn.new('ShaderNodeMixRGB');tint.blend_type='MULTIPLY';tint.inputs[0].default_value=1.
    sl.new(sr.outputs['Color'],tint.inputs[1]);sl.new(object_info.outputs['Color'],tint.inputs[2]);sl.new(tint.outputs['Color'],skin_emission.inputs['Color'])
    metal=H.material('C01 dark worn steel','#525b70','#343649')
    # A higher normal-lighting threshold preserves the cylinder curvature in
    # this nearly frontal view. Local procedural wear is attached to the mesh.
    metal_nodes=metal.node_tree.nodes;metal_links=metal.node_tree.links
    metal_ramp=next(n for n in metal_nodes if n.bl_idname=='ShaderNodeValToRGB')
    metal_ramp.color_ramp.elements[1].position=.78
    metal_em=next(n for n in metal_nodes if n.bl_idname=='ShaderNodeEmission')
    coords=metal_nodes.new('ShaderNodeTexCoord');wear=metal_nodes.new('ShaderNodeTexNoise')
    wear.inputs['Scale'].default_value=7.;wear.inputs['Detail'].default_value=2.;wear.inputs['Roughness'].default_value=.70
    metal_links.new(coords.outputs['Generated'],wear.inputs['Vector'])
    wear_range=metal_nodes.new('ShaderNodeMapRange');wear_range.inputs['From Min'].default_value=0.;wear_range.inputs['From Max'].default_value=1.
    wear_range.inputs['To Min'].default_value=.86;wear_range.inputs['To Max'].default_value=1.08
    metal_links.new(wear.outputs['Fac'],wear_range.inputs['Value'])
    multiply=metal_nodes.new('ShaderNodeMixRGB');multiply.blend_type='MULTIPLY';multiply.inputs[0].default_value=1.
    metal_links.new(metal_ramp.outputs['Color'],multiply.inputs[1]);metal_links.new(wear_range.outputs['Result'],multiply.inputs[2])
    metal_links.new(multiply.outputs['Color'],metal_em.inputs['Color'])
    inside=H.material('C01 polished inner steel','#b9d9e8','#9fa18c')
    inner_ramp=next(n for n in inside.node_tree.nodes if n.bl_idname=='ShaderNodeValToRGB').color_ramp
    inner_ramp.interpolation='EASE';inner_ramp.elements[1].position=.80
    inner_ramp.elements.new(.30).color=H.rgba('#5e85ad')
    letters=H.material('C01 raised 1000 LB','#969eb1','#5c607a')
    ink=H.material('C01 dark ink','#211d2c')
    front=H.empty('Front shell hinged group',cuffroot,(1.03,0,0))
    rear=H.empty('Rear shell hinged group',cuffroot,(1.03,0,0))
    ring_half('Front numbered half',front,math.pi,math.tau,metal,inside)
    ring_half('Back half',rear,0,math.pi,metal,inside)
    label(front,letters)
    rear_details(rear,metal)
    # Hinge at the physical right seam, barrel axis parallel to the wrist.
    for z in [-.48,0,.48]:
        obj=H.sphere('Hinge barrel',(-.025,.055,z),(.055,.07,.16),metal,front,.007,24,16)
    latchroot=H.empty('Latch pivot',front,(-2.02,-.65,.09))
    latch=H.box('Latch plate',(-.11,-.10,0),(.42,.14,.49),metal,latchroot,.06,.009)
    H.sphere('Latch thumb polished spot',(-.11,-.181,-.02),(.13,.012,.17),letters,latchroot,.003,24,16)
    for z in [-.32,.32]:H.sphere('Latch end pin',(-.11,-.04,z),(.15,.14,.105),metal,latchroot,.008,24,16)
    mainhand=hand('Wearing hand',wristroot,skin)
    mainhand['root'].location=(0,0,-.89)
    helper=hand('Unlocking hand',viewroot,skin)
    helper['root'].scale=(.74,.74,.74)
    helper['palm'].location=(.025,-.01,-.65)
    helper['palm'].scale=(1.20,1.08,1.20)
    helper['nails'][1].scale=(1.35,1,1.60)
    helper['thumb_nail'].scale=(1.30,1,1.50)
    for finger in helper['fingers']:
        finger['tube']['radii']=tuple(r*1.30 for r in finger['tube']['radii'])
    # Rust/steel fragments released by the latch; deterministic geometry.
    dust=[];rng=random.Random(1000360)
    dustm=[H.material('Cuff dust ochre','#ab7966'),H.material('Cuff dust steel','#5c6574')]
    for i in range(25):
        o=H.box('Latch dust '+str(i),(0,0,0),(.022,.014,.022),dustm[i%2],viewroot,0,.001)
        dust.append((o,(rng.uniform(-.45,.55),rng.uniform(-.3,.15),rng.uniform(-.4,.4)),rng.uniform(.7,1.2)))
    glintroot=H.empty('Cuff transient specular star',front)
    glintroot.location=surface_point(.64,.50,1.07)
    glintmat=H.material('Cuff star white','#ffffff')
    for j in range(4):
        angle=j*math.pi/2;pts=[(0,-.004,0),(.02*math.cos(angle+.5),-.004,.02*math.sin(angle+.5)),(.20*math.cos(angle),-.004,.20*math.sin(angle)),(.02*math.cos(angle-.5),-.004,.02*math.sin(angle-.5))]
        H.patch('Specular star ray',pts,glintmat,glintroot)
    camera_data=bpy.data.cameras.new('C01 matched closeup camera');camera=bpy.data.objects.new('C01 matched closeup camera',camera_data);scene.collection.objects.link(camera)
    camera_data.type='PERSP';camera_data.lens=64;camera_data.sensor_width=36;camera_data.sensor_fit='HORIZONTAL'
    camera_data.clip_start=.05;camera_data.clip_end=200
    focus=H.empty('C01 wrist focus',viewroot,(0,-.55,0))
    camera_data.dof.use_dof=True;camera_data.dof.focus_object=focus;camera_data.dof.aperture_fstop=.45;camera_data.dof.aperture_blades=8
    scene.camera=camera
    ctx={'camera':camera,'viewroot':viewroot,'cuffroot':cuffroot,'wristroot':wristroot,'mainhand':mainhand,'helper':helper,
         'front':front,'rear':rear,'latchroot':latchroot,'skin_fill_vector':fill,'skin_fill_strength':fill_strength,'skin':skin,'metal':metal,'letters':letters,'dust':dust,'glint':glintroot,
         'range':[FIRST,END],'contact_metrics':{},'coverage_status':'CLOSEUP_ONLY_UNREVIEWED'}
    ctx['pose_cache']={}
    deform=[]
    for rig in (mainhand,helper):
        for tube in [rig['forearm'],rig['wrist'],rig['thumb']]+[f['tube'] for f in rig['fingers']]:
            deform.extend(o for o in (tube['object'],tube['ink']) if o)
    deform.extend([mainhand['palm'],mainhand['palm_ink']])
    ctx['deform_meshes']=deform
    transforms=[camera,viewroot,cuffroot,wristroot,front,rear,latchroot,glintroot,
                mainhand['root'],mainhand['distal'],helper['root'],helper['distal'],mainhand['palm'],helper['palm']]
    transforms.extend(mainhand['nails']+helper['nails']+[mainhand['thumb_nail'],helper['thumb_nail']])
    transforms.extend(o for o,_,_ in dust)
    ctx['transform_objects']=transforms
    def descendants(o):
        return [o]+[child for c in o.children for child in descendants(c)]
    visibility=descendants(helper['root'])+descendants(glintroot)
    for o in mainhand['nails']+[mainhand['thumb_nail']]+[o for o,_,_ in dust]:visibility.extend(descendants(o))
    ctx['visibility_objects']=list({o.name:o for o in visibility}.values())
    evaluate(ctx,FIRST)
    return ctx


def set_ramp_colors(mat,bright,shade):
    ramp=next((n for n in mat.node_tree.nodes if n.bl_idname=='ShaderNodeValToRGB'),None)
    if ramp:
        ramp.color_ramp.elements[0].color=shade;ramp.color_ramp.elements[1].color=bright


def fit_transfer_hand(ctx,frame,distance,weight):
    """Late grip uses rounded 3D palm sections and surface-constrained fingers.

    The screen measurements below are authored landmarks from the supplied
    footage, converted into camera-space 3D control points, not image planes.
    """
    from mathutils import Matrix
    rig=ctx['mainhand'];u=ease((frame-382)/4)
    view=ctx['viewroot'].matrix_world;view_inv=view.inverted()
    def vpoint(p,y=-.70):
        return Vector(((p[0]-960)*(distance+y)/3413.333333,y,(540-p[1])*(distance+y)/3413.333333))
    def world(p,y=-.70):return view@vpoint(p,y)
    def tween(a,b):return tuple(interp(x,y,u) for x,y in zip(a,b))
    early=frame<382
    def mix_nested(a,b,t):
        if isinstance(a,(tuple,list)):return [mix_nested(x,y,t) for x,y in zip(a,b)]
        return interp(a,b,t)
    def earlier(keys):
        for (fa,a),(fb,b) in zip(keys,keys[1:]):
            if frame<=fb:return mix_nested(a,b,clamp((frame-fa)/(fb-fa)))
        return keys[-1][1]
    def update_blend(tube,points,radii,rounded=False):
        objs=[o for o in (tube['object'],tube['ink']) if o]
        old={o.name:[v.co.copy() for v in o.data.vertices] for o in objs}
        old_radii=tube['radii'];tube['radii']=radii
        inv=tube['object'].matrix_world.inverted()
        pp=[inv@p for p in points]
        if rounded:rounded_finger(tube,pp[0],pp[1],pp[-1],pp[2] if len(pp)==4 else None)
        else:H.update_tube(tube,*pp)
        tube['radii']=old_radii
        for obj in objs:
            for vert,base in zip(obj.data.vertices,old[obj.name]):vert.co=base.lerp(vert.co,weight)
            obj.data.update()
    # An elliptical loft forms a continuous metacarpal body. Ring sections
    # retain real depth and normal-based shading in every camera direction.
    sections382=[(640,135,40,-65,.16),(700,175,65,-100,.21),(785,245,75,-120,.26),(890,315,70,-125,.27),(995,375,55,-105,.25),(1070,415,40,-85,.22)]
    sections386=[(640,160,20,-65,.16),(690,180,40,-90,.21),(770,220,55,-110,.26),(850,245,50,-110,.27),(925,260,40,-85,.25),(965,275,25,-60,.22)]
    palm=rig['palm'];inv=palm.matrix_world.inverted();around=32
    if early:
        sections378=[(1140,430,50,-65,.16),(1170,480,70,-80,.21),(1210,550,80,-85,.26),(1250,620,75,-70,.27),(1280,670,70,-45,.25),(1300,700,60,-35,.22)]
        sections380=[(1110,400,45,-65,.16),(1140,430,55,-75,.21),(1170,470,65,-70,.26),(1200,505,60,-65,.27),(1225,535,55,-45,.25),(1240,555,45,-30,.22)]
        sections381=[(750,155,45,-75,.16),(810,210,65,-115,.21),(890,275,70,-135,.26),(980,335,65,-120,.27),(1050,365,60,-100,.25),(1110,385,40,-80,.22)]
        sections=earlier([(378,sections378),(380,sections380),(381,sections381),(382,sections382)])
    else:sections=[tween(a,b) for a,b in zip(sections382,sections386)]
    for k,(cx,cy,dx,dy,depth) in enumerate(sections):
        for j in range(around):
            a=math.tau*j/around;cc=math.copysign(abs(math.cos(a))**.88,math.cos(a));ss=math.sin(a)
            target=inv@world((cx+dx*cc,cy+dy*cc),(.10 if frame<=380 else -.70)+depth*ss)
            v=palm.data.vertices[k*around+j];v.co=v.co.lerp(target,weight)
    palm.data.update()
    for vert,src in zip(rig['palm_ink'].data.vertices,palm.data.vertices):vert.co=src.co+src.normal*.016
    rig['palm_ink'].data.update()
    wrist=tween((640,135),(640,160));middle=tween((280,35),(280,65));end=tween((-300,-110),(-300,-55))
    if early:
        wrist=sections[0][:2]
        middle=earlier([(378,(650,140)),(380,(700,150)),(381,(300,50)),(382,(280,35))])
        end=earlier([(378,(-300,-300)),(380,(0,-200)),(381,(-300,-150)),(382,(-300,-110))])
    update_blend(rig['forearm'],[world(wrist,.10 if frame<=380 else -.70),world(middle),world(end)],(.33,.47,.60) if early else (.27,.35,.45))
    wp=[world(sections[j][:2],.10 if frame<=380 else -.70) for j in (0,1,2)] if early else [world(wrist),world(tween((675,155),(675,175))),world(tween((710,185),(710,195)))]
    update_blend(rig['wrist'],wp,(.27,.30,.35))
    bases382=[(970,360),(1030,290),(1070,250),(1090,240)]
    mids382=[(1060,460),(1120,365),(1150,300),(1150,290)]
    pips382=[(1140,530),(1200,420),(1200,345),(1190,335)]
    bases386=[(925,210),(965,190),(1005,200),(1025,230)]
    mids386=[(960,300),(1000,270),(1040,280),(1060,300)]
    pips386=[(1015,385),(1055,355),(1090,335),(1100,335)]
    surface382=[(.03,-.725),(.5283,-.3709),(.5594,.1636),(.5606,.725)]
    surface386=[(1.9821,-.4753),(2.0491,-.0392),(1.6953,.6582),(1.5667,.725)]
    if early:
        b378=[(1200,620),(1260,630),(1320,650),(1350,640)];m378=[(1250,730),(1320,750),(1370,750),(1380,740)];p378=[(1300,820),(1370,850),(1420,830),(1420,800)];t378=[(1340,880),(1420,890),(1430,860),(1420,820)]
        b380=[(1190,520),(1230,510),(1270,510),(1300,510)];m380=[(1210,590),(1250,600),(1310,610),(1320,600)];p380=[(1220,670),(1260,690),(1330,680),(1350,650)];t380=[(1240,720),(1290,735),(1350,720),(1360,680)]
        b381=[(1010,330),(1070,290),(1120,270),(1140,285)];m381=[(1120,480),(1190,450),(1150,330),(1170,315)];p381=[(1210,560),(1280,560),(1170,355),(1180,320)];t381=[(1260,665),(1320,650),(1160,370),(1180,320)]
        bases=earlier([(378,b378),(380,b380),(381,b381),(382,bases382)])
        mids=earlier([(378,m378),(380,m380),(381,m381),(382,mids382)])
        pips=earlier([(378,p378),(380,p380),(381,p381),(382,pips382)])
        tips=earlier([(378,t378),(380,t380),(381,t381),(382,[(1130,635),(1200,490),(1200,420),(1190,355)])])
    for i,finger in enumerate(rig['fingers']):
        if early:
            depth=.10 if frame<=380 or i<2 else -.85
            tip=world(tips[i],depth)
            pts=[world(bases[i],.10 if frame<=380 else -.70),world(mids[i],depth),world(pips[i],depth),tip]
        else:
            angle,zz=tween(surface382[i],surface386[i]);radius=1.035
            tip=ctx['rear'].matrix_world@Vector((radius*math.cos(angle)-1.03,radius*math.sin(angle),zz))
            tip_depth=(view_inv@tip).y
            pts=[world(tween(bases382[i],bases386[i])),world(tween(mids382[i],mids386[i]),-.92),world(tween(pips382[i],pips386[i]),tip_depth-.18),tip]
        rr=finger['radius']*.87
        update_blend(finger['tube'],pts,(rr,rr*.96,rr*.83),True)
        H.set_visible(rig['nails'][i],False)
    # The thumb initially steadies the lower swinging half, then releases it
    # while the four fingers retain contact with the upper half.
    angle=5.34490868
    start=ctx['front'].matrix_world@Vector((1.035*math.cos(angle)-1.03,1.035*math.sin(angle),.3282))
    finish=ctx['rear'].matrix_world@Vector((-.76,.79,-.737))
    tip=start.lerp(finish,u)
    base=world(tween((970,340),(850,270)),y=-.55)
    mid=world(tween((900,505),(830,420)),-.98)
    if early:
        aa=earlier([(378,(1130,540)),(380,(1120,490)),(381,(960,350)),(382,(970,340))])
        bb=earlier([(378,(1040,660)),(380,(1100,560)),(381,(905,450)),(382,(900,505))])
        cc=earlier([(378,(1020,750)),(380,(1110,610)),(381,(890,500)),(382,(912,576))])
        depth=.10 if frame<=380 else -.90
        base,mid,tip=[world(p,depth) for p in (aa,bb,cc)]
    update_blend(rig['thumb'],[base,mid,tip],(.19,.16,.13),True)
    inv=rig['distal'].matrix_world.inverted();direction=(inv@tip-inv@mid).normalized()
    facing=inv.to_3x3()@(view.to_3x3()@Vector((0,-1,0)))
    normal=(facing-direction*direction.dot(facing)).normalized();side=normal.cross(direction).normalized()
    nail=rig['thumb_nail'];target=inv@tip-direction*.14+normal*.13
    nail.location=nail.location.lerp(target,weight)
    quat=Matrix((side,normal,direction)).transposed().to_quaternion()
    nail.rotation_euler=nail.rotation_euler.to_quaternion().slerp(quat,weight).to_euler()
    H.set_visible(nail,True)
    ctx['contact_metrics']['wearing_hand_grip']='source-conformed wrist withdrawal inside cuff; contact requires visual review' if early else 'four 3D fingertip centers constrained to rear outer surface; thumb transfers halves'
    ctx['contact_metrics']['rear_tip_radial_offset_model_units']=None if early else .005
    ctx['contact_metrics']['late_palm']='rounded six-section volumetric loft from source landmarks'


def evaluate(ctx,source_frame):
    if not FIRST <= source_frame < END:
        raise ValueError('C01 cuff close-up implements source [308,387); other cuts require separate scenes')
    f=source_frame
    palm=ctx['mainhand']['palm']
    for v,co in zip(palm.data.vertices,ctx['mainhand']['palm_base']):v.co=co
    palm.data.update()
    for v,src in zip(ctx['mainhand']['palm_ink'].data.vertices,palm.data.vertices):v.co=src.co+src.normal*.016
    distance,pitch=sample([(308,9.25,35),(324,9.7,35),(350,10.3,32),(368,10.6,28),(378,12.0,20),(386,12.8,10)],f)
    pitch=math.radians(pitch)
    ctx['camera'].location=(0,-distance*math.cos(pitch),distance*math.sin(pitch))
    ctx['camera'].rotation_euler=(-ctx['camera'].location).to_track_quat('-Z','Y').to_euler()
    ctx['viewroot'].rotation_euler=(-pitch,0,0)
    ctx['skin_fill_vector'].inputs[1].default_value=(0,-math.cos(pitch),math.sin(pitch))
    ctx['skin_fill_strength'].inputs[1].default_value=.58*ease((f-378)/4)
    detach=ease((f-378)/8)
    hand_transfer=ease((f-380)/2)
    hand_variant=ctx.get('hand_variant',{'x':-1.60,'z':1.45,'yaw':-78,'distal':0})
    opening=ease((f-369)/9)
    angle=math.radians(sample([(308,-44),(350,-42),(370,-43),(378,-61),(386,-25)],f)[0])
    # The source keeps the numbered half facing camera through F381, then
    # transfers the open cuff in a rapid pose change at F382.
    if f<=378:
        xx,zz,rx,ry,rz,sc=.30,.25,-21*opening,math.degrees(angle),0,1.03
    elif f<382:
        xx,zz,rx,ry,rz,sc=sample([(308,.30,.25,0,-44,0,1.03),(370,.30,.25,0,-43,0,1.03),(378,.30,.25,-21,-61,0,1.03),(380,.662775,.187048,-42.9500,-30.6190,32.8877,.991728),(381,.761373,-.239335,-41.2010,-28.5923,11.5515,.926170)],f)
    else:
        xx,zz,rx,ry,rz,sc=sample([(382,1.420829,-.275385,57.4134,-17.4254,190.114,.872459),(386,.424757,-.336509,71.3843,10.0374,137.6655,.813004)],f)
    ctx['cuffroot'].location=(xx,0,zz)
    ctx['cuffroot'].scale=(sc,sc,sc*(1.10/1.03 if f<=378 else 1))
    ctx['cuffroot'].rotation_euler=tuple(math.radians(v) for v in (rx,ry,rz))
    ctx['wristroot'].location=(interp(.34,hand_variant['x'],hand_transfer),interp(0,-.04,hand_transfer),interp(.17,hand_variant['z'],hand_transfer))
    ctx['wristroot'].rotation_euler=(-math.radians(21)*opening,interp(angle,math.radians(hand_variant['yaw']),hand_transfer),0)
    ctx['front'].rotation_euler=(0,0,math.radians(72 if f>=382 else 0))
    ctx['rear'].rotation_euler=(0,0,math.radians(sample([(308,0),(373,0),(378,-28),(380,-63.1905),(381,-62.0216)],f)[0] if f<382 else 0))
    # Explicit local art-direction sweep hook; no production change unless the
    # caller supplies a variant. Contact targets below use the resulting mesh.
    variant=ctx.get('pose_variant')
    if variant:
        ctx['cuffroot'].rotation_euler=tuple(math.radians(v) for v in variant['rotation_degrees'])
        ctx['rear'].rotation_euler.z=math.radians(variant.get('rear_degrees',-150))
        if 'scale' in variant:ctx['cuffroot'].scale=(variant['scale'],)*3
    latch_angle=math.radians(78)*ease((f-357)/6)
    ctx['latchroot'].rotation_euler=(0,latch_angle,0)
    # Main wrist opens at exactly the observed removal interval, then grips the rim.
    finger_closed=interp(.92,.12,ease((f-370)/8))
    finger_closed=interp(finger_closed,.42,ease((f-378)/2))
    ctx['mainhand']['root'].location.z=interp(-.89,-.42,opening)
    ctx['mainhand']['distal'].rotation_euler=(0,math.radians(interp(34,hand_variant['distal'],hand_transfer))*opening,0)
    ctx['mainhand']['palm'].scale=(interp(1,.78,opening),1,1)
    ctx['mainhand']['forearm']['radii']=tuple(interp(a,b,opening) for a,b in zip((.63,.74,.83),(.30,.60,.83)))
    H.update_tube(ctx['mainhand']['forearm'],(0,0,.10),(.01,.04,1.7),(-.12,.12,3.9))
    ctx['mainhand']['wrist']['radii']=tuple(interp(a,b,opening) for a,b in zip((.62,.51,.49),(.30,.28,.27)))
    wrist_end=ctx['mainhand']['distal'].rotation_euler.to_matrix()@Vector((0,0,-.50))
    H.update_tube(ctx['mainhand']['wrist'],(0,0,.22),(0,0,-.10),wrist_end)
    pose_hand(ctx['mainhand'],finger_closed,spread=.35*ease((f-372)/6),curl_sign=1)
    for nail in ctx['mainhand']['nails']:H.set_visible(nail,f>=375)
    # Helper hand is independently attached to the latch while touching it.
    release=ease((f-363)/8)
    helper=ctx['helper'];helper['root'].location=(-1.60-1.65*release,-.70,-.90-.20*release)
    helper['root'].rotation_euler=(0,math.radians(-104)-math.radians(12)*release,math.radians(-8))
    H.set_visible(helper['root'],f<=374)
    bpy.context.view_layer.update()
    targets=None;middles=None;pips=None;thumb_target=None
    if f<371:
        targets=[];middles=[];pips=[]
        inv=helper['distal'].matrix_world.inverted()
        view_inv=ctx['viewroot'].matrix_world.inverted()
        # Source topology: the upper two fingers curl behind the left seam;
        # one front finger folds back toward the palm, exposing its nail;
        # the thumb opposes it on the latch face. Four front-pointing tips
        # create an incorrect claw silhouette and are not used here.
        paths=[
            ((-1.35,-.40,-.15),(-1.20,-.30,-.10),(-1.52,-.20,.18)),
            ((-1.25,-.72,.03),(-1.05,-1.00,.25),(-1.51,-1.05,.48)),
            ((-1.36,-.35,.83),(-1.08,.40,.65),(-1.08,.55,.38)),
            ((-1.22,-.25,.95),(-.98,.50,.88),(-1.00,.50,.60))]
        for mid,pip,tip in paths:
            middles.append(tuple(inv@(ctx['cuffroot'].matrix_world@Vector(mid))))
            pips.append(tuple(inv@(ctx['cuffroot'].matrix_world@Vector(pip))))
            targets.append(tuple(inv@(ctx['cuffroot'].matrix_world@Vector(tip))))
        pips[1]=tuple(inv@(ctx['latchroot'].matrix_world@Vector((-.06,-.35,.16))))
        thumb_target=(tuple(inv@(ctx['cuffroot'].matrix_world@Vector((-1.38,-1.18,-.20)))),
                      tuple(inv@(ctx['latchroot'].matrix_world@Vector((-.11,-.30,-.04)))))
        ctx['contact_metrics']={'helper_grip_mode':'two fingers wrap behind cuff; front-finger middle joint and thumb follow latch',
                                'held_contact_frames':[308,364],'held_pose_weight':1-release}
    else:ctx['contact_metrics']={'helper_fingertips_mode':'released','release_start_frame':364}
    pose_hand(helper,.85*(1-release),spread=release,targets=targets,middles=middles,pips=pips,thumb_target=thumb_target,target_weight=1-release)
    if release<1:
        for i,nail in enumerate(helper['nails']):H.set_visible(nail,i==1)
        a,b=map(Vector,thumb_target)
        helper['thumb_nail'].location=a.lerp(b,.55)+Vector((0,-.105,0))
    # During the final transfer, contact targets lie on the real outer free rim.
    # The grip is blended in while the wrist clears; tips never teleport to it.
    grip=ease((f-380)/2)
    if grip:
        bpy.context.view_layer.update()
        inv=ctx['mainhand']['distal'].matrix_world.inverted()
        grip_targets=[];grip_middles=[];grip_pips=[]
        view_inv=ctx['viewroot'].matrix_world.inverted()
        for i in range(4):
            world=ctx['rear'].matrix_world@Vector((-1.28,1.02,-.48+i*.28))
            grip_targets.append(tuple(inv@world))
            local=view_inv@world
            grip_middles.append(tuple(inv@(ctx['viewroot'].matrix_world@(local+Vector((-.02,-.20,.24))))))
            grip_pips.append(tuple(inv@(ctx['viewroot'].matrix_world@(local+Vector((.005,-.22,.075))))))
        thumb_world=ctx['rear'].matrix_world@Vector((-.76,.79,-.80))
        thumb_end=inv@thumb_world
        pose_hand(ctx['mainhand'],finger_closed,targets=grip_targets,middles=grip_middles,pips=grip_pips,curl_sign=1,target_weight=grip,
                  thumb_target=(tuple(inv@(ctx['viewroot'].matrix_world@Vector((-.43,-1.0,.30)))),tuple(thumb_end)),
                  thumb_base=tuple(inv@(ctx['viewroot'].matrix_world@Vector((-.50,-1.0,.75)))))
        for nail in ctx['mainhand']['nails']:H.set_visible(nail,False)
        # Dorsal thumb nail follows the thumb tangent and faces the camera.
        from mathutils import Matrix
        thumb_mid=inv@(ctx['viewroot'].matrix_world@Vector((-.43,-1.0,.30)))
        direction=(thumb_end-thumb_mid).normalized()
        facing=inv.to_3x3()@(ctx['viewroot'].matrix_world.to_3x3()@Vector((0,-1,0)))
        normal=(facing-direction*direction.dot(facing)).normalized()
        side=normal.cross(direction).normalized()
        nail=ctx['mainhand']['thumb_nail'];nail.location=thumb_end-direction*.14+normal*.146
        nail.rotation_euler=Matrix((side,normal,direction)).transposed().to_euler()
        ctx['contact_metrics']['wearing_hand_grip']='blended real cuff rim targets'
        ctx['contact_metrics']['wearing_hand_grip_weight']=grip
    if f>=379:fit_transfer_hand(ctx,f,distance,1.)
    # Fingers are in the cool cuff interior at F379/380. The first two
    # fingertips remain inside during the F381 transfer; the forearm stays lit.
    for o in ctx['deform_meshes']:o.color=(1,1,1,1)
    shadow=ease((f-378)/2) if 378<=f<=380 else 0.
    tint=H.rgba('#b8afd0')
    if shadow:
        for o in [ctx['mainhand']['palm'],ctx['mainhand']['thumb']['object']]+[q['tube']['object'] for q in ctx['mainhand']['fingers']]:o.color=tuple(interp(1,c,shadow) for c in tint)
    if f==381:
        for q in ctx['mainhand']['fingers'][:2]:q['tube']['object'].color=tint
    # Source brightens from cool lavender into sunlit white across 10.8–11.4s.
    sun=ease((f-324)/18)
    mixcol=lambda a,b:tuple(interp(x,y,sun) for x,y in zip(H.rgba(a),H.rgba(b)))
    set_ramp_colors(ctx['skin'],mixcol('#b9b4d5','#fffdfb'),mixcol('#8e84ad','#aaa1c3'))
    set_ramp_colors(ctx['metal'],mixcol('#525b70','#696b73'),mixcol('#343649','#4b4c57'))
    set_ramp_colors(ctx['letters'],mixcol('#969eb1','#d4d4cb'),mixcol('#5c607a','#82838a'))
    glint=max(0.,1-abs(f-358)/8);ctx['glint'].scale=(glint,glint,glint)
    bpy.context.view_layer.update()
    origin=ctx['viewroot'].matrix_world.inverted()@(ctx['latchroot'].matrix_world@Vector((-.2,-.2,-.2)))
    for i,(obj,velocity,seed_scale) in enumerate(ctx['dust']):
        age=(f-(359+i%5))/30
        active=0<=age<=.72;H.set_visible(obj,active)
        if active:
            obj.location=origin+Vector((velocity[0]*age,velocity[1]*age,velocity[2]*age-1.8*age*age))
            obj.rotation_euler=(age*5+i*.7,age*3,age*6)
            s=seed_scale*(1-age*.6);obj.scale=(s,s,s)
    bpy.context.view_layer.update()
    return {'source_frame':f,'latch_degrees':math.degrees(latch_angle),'rear_half_degrees':math.degrees(ctx['rear'].rotation_euler.z),
            'cuff_attached_to_wrist':f<379,'coverage':'closeup only','visual_approved':False}


def bake(ctx,blender_frame):
    """Cache already evaluated mesh pose and key editable object/material channels.

    Call evaluate(ctx, source_frame) first; Blender timeline uses source_frame+1.
    Shape keys are installed by finalize only after procedural renders are done.
    """
    frame=int(blender_frame)
    poses={}
    for obj in ctx['deform_meshes']:
        values=array('f',[0.])*(len(obj.data.vertices)*3)
        obj.data.vertices.foreach_get('co',values)
        poses[obj.name]=values
        obj.keyframe_insert(data_path='color',frame=frame)
    ctx['pose_cache'][frame]=poses
    for obj in ctx['transform_objects']:
        for field in ('location','rotation_euler','scale'):
            obj.keyframe_insert(data_path=field,frame=frame)
        if obj.rotation_mode=='QUATERNION':obj.keyframe_insert(data_path='rotation_quaternion',frame=frame)
    for obj in ctx['visibility_objects']:
        obj.keyframe_insert(data_path='hide_render',frame=frame)
        obj.keyframe_insert(data_path='hide_viewport',frame=frame)
    for mat in (ctx['skin'],ctx['metal'],ctx['letters']):
        for node in mat.node_tree.nodes:
            if node.bl_idname=='ShaderNodeValToRGB':
                for elem in node.color_ramp.elements:elem.keyframe_insert(data_path='color',frame=frame)
    ctx['skin_fill_vector'].inputs[1].keyframe_insert(data_path='default_value',frame=frame)
    ctx['skin_fill_strength'].inputs[1].keyframe_insert(data_path='default_value',frame=frame)
    ctx['camera'].data.keyframe_insert(data_path='lens',frame=frame)
    for channel in ('aperture_fstop','focus_distance'):
        ctx['camera'].data.dof.keyframe_insert(data_path=channel,frame=frame)
    return {'blender_frame':frame,'deforming_meshes':len(poses)}


def _action_curves(action):
    if hasattr(action,'fcurves'):
        yield from action.fcurves
    else:
        # Blender 5 layered action representation.
        for layer in action.layers:
            for strip in layer.strips:
                for bag in getattr(strip,'channelbags',[]):yield from bag.fcurves


def finalize(ctx):
    """Install linear per-frame blend shapes; saved .blend plays without Python."""
    if not ctx['pose_cache']:return ctx
    for obj in ctx['deform_meshes']:
        if obj.data.shape_keys:obj.shape_key_clear()
        obj.shape_key_add(name='Basis')
        for frame,poses in sorted(ctx['pose_cache'].items()):
            key=obj.shape_key_add(name=f'Source_{frame-1:06d}')
            key.data.foreach_set('co',poses[obj.name])
            key.value=0.;key.keyframe_insert(data_path='value',frame=frame-1)
            key.value=1.;key.keyframe_insert(data_path='value',frame=frame)
            key.value=0.;key.keyframe_insert(data_path='value',frame=frame+1)
    for action in bpy.data.actions:
        for curve in _action_curves(action):
            interpolation='CONSTANT' if curve.data_path.endswith(('hide_render','hide_viewport')) else 'LINEAR'
            for point in curve.keyframe_points:point.interpolation=interpolation
    ctx['baked_source_frames']=[f-1 for f in sorted(ctx['pose_cache'])]
    ctx['pose_cache'].clear()
    return ctx
