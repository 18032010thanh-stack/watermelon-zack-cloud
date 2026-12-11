"""C01 cuff sequence, source frames [308,584), entirely authored in Blender.

The R05 close-up logic is preserved for [308,387). The continuation contains
a held cuff, volumetric hand, chalk line meshes, reconstructed stadium,
release, impact, pressure wave and scoreboard damage. Visual approval remains
false: this is an editable reconstruction from a supplied MP4, not source assets.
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


def _build_closeup():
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


def _evaluate_closeup(ctx,source_frame):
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


def _bake_closeup(ctx,blender_frame):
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


def _finalize_closeup(ctx):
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


# C01 continuation. Source observations are kept in cuff_timing.json. The
# closed-up 308..386 evaluator above remains unchanged from the R05 handoff.
WIDE_FIRST,WIDE_END,IMPACT_END=387,536,584
WIDE_DISTANCE=16.
WIDE_FOCAL_PX=3413.333333333


def _descendants(root):
    return [root]+[q for child in root.children for q in _descendants(child)]


def _wide_point(px,py,depth=0.):
    return Vector(((px-960)*(WIDE_DISTANCE+depth)/WIDE_FOCAL_PX,depth,
                   (540-py)*(WIDE_DISTANCE+depth)/WIDE_FOCAL_PX))


def _world_ground(px,py,height=-2.5):
    depth=-height*WIDE_FOCAL_PX/(py-540)-WIDE_DISTANCE
    return ((px-960)*(WIDE_DISTANCE+depth)/WIDE_FOCAL_PX,depth,height)


def _wide_background(ctx):
    """Physical stadium architecture, seating, people, trees and equipment.

    Screen-space measurements choose the camera composition; they are converted
    into vertices in several real depth layers, with physical ground contact.
    """
    from assets.environment_helpers import Batch,Lines
    coll=bpy.context.collection;root=H.empty('C01 wide stadium root')
    solids=Batch('C01 wide stadium architecture',coll,root)
    crowd=Batch('C01 wide spectators',coll,root)
    foliage=Batch('C01 wide tree canopy and clouds',coll,root)
    lines=Lines('C01 wide stadium rails',coll,root)
    m=lambda name,col,shade=None:H.material('C01 wide '+name,col,shade)
    cream=m('plaster cream','#e6d3aa');light=m('plaster highlight','#f1e2c5');creamshade=m('plaster shade','#b7a78c')
    red=m('red stairs','#9c3f3c');blue=m('equipment blue','#16447d');bluelight=m('equipment edge','#316493')
    metal=m('rack steel','#3b3c4d');roof=m('slate roof','#536275');roofshade=m('slate roof shade','#435064')
    grass=m('grass','#76a93e');darkgrass=m('grass dark','#4b7e39');sky=m('sky','#62a3d1')
    n=grass.node_tree.nodes;l=grass.node_tree.links;em=next(q for q in n if q.bl_idname=='ShaderNodeEmission')
    tex=n.new('ShaderNodeTexNoise');tex.inputs['Scale'].default_value=1.5;tex.inputs['Detail'].default_value=3.5
    coord=n.new('ShaderNodeTexCoord');l.new(coord.outputs['Object'],tex.inputs['Vector'])
    ramp=n.new('ShaderNodeValToRGB');ramp.color_ramp.elements[0].color=H.rgba('#5a9135');ramp.color_ramp.elements[1].color=H.rgba('#9acb4b')
    l.new(tex.outputs['Fac'],ramp.inputs[0]);l.new(ramp.outputs[0],em.inputs['Color'])
    solids.box((0,12,-2.54),(70,85,.08),grass)
    # The near curved track corner projects into the bottom-right of this view.
    solids.poly([_world_ground(x,y,-2.49) for x,y in [(1140,1190),(2100,930),(2100,1210)]],m('track','#ad4436'))
    lines.add([_world_ground(x,y,-2.48) for x,y in [(1140,1190),(1460,1095),(1810,1007),(2100,930)]],cream,.025)
    # An authored sky plane is geometry with a procedural gradient, not imagery.
    solids.box((0,78,24),(160,1,78),sky)
    sky_n=sky.node_tree.nodes;sky_l=sky.node_tree.links
    tc=sky_n.new('ShaderNodeTexCoord');sep=sky_n.new('ShaderNodeSeparateXYZ');sky_l.new(tc.outputs['Generated'],sep.inputs[0])
    sr=sky_n.new('ShaderNodeValToRGB');sr.color_ramp.elements[0].color=H.rgba('#84bddf');sr.color_ramp.elements[1].color=H.rgba('#458fc5')
    sky_l.new(sep.outputs['Z'],sr.inputs[0]);sky_l.new(sr.outputs[0],next(q for q in sky_n if q.bl_idname=='ShaderNodeEmission').inputs['Color'])
    cloudmat=m('cloud rounded shading','#f6f8ef','#9caec8')
    cloudr=next(q for q in cloudmat.node_tree.nodes if q.bl_idname=='ShaderNodeValToRGB').color_ramp;cloudr.interpolation='EASE';cloudr.elements[0].position=-.25;cloudr.elements[1].position=.72
    cloud=[cloudmat]*3
    rng=random.Random(1000387)
    for i,(px,py,rx,rz) in enumerate([(930,80,180,95),(1150,70,170,120),(1340,80,210,100),(1520,160,190,90),(1020,205,160,95),(1240,220,185,75),(790,220,90,70),(1710,210,80,50)]):
        p=_wide_point(px,py,59);scale=(WIDE_DISTANCE+59)/WIDE_FOCAL_PX
        foliage.ellipsoid(p,(rx*scale,2.0,rz*scale),cloud,20,10)
    # Main building and the blank right wall occupy different depths.
    def screen_box(x0,y0,x1,y1,depth,thickness,mat,side=None,top=None):
        a,b=_wide_point(x0,y0,depth),_wide_point(x1,y1,depth)
        solids.box(((a.x+b.x)/2,depth+thickness/2,(a.z+b.z)/2),(b.x-a.x,thickness,a.z-b.z),mat,side,top)
    wall=m('right wall','#b4b1b7');wallshade=m('right wall shade','#97939f')
    screen_box(1055,374,2110,792,19,1.1,wall,wallshade)
    p0=_wide_point(1055,374,19);p1=_wide_point(2110,320,19)
    solids.poly([tuple(p0),tuple(p1),tuple(p1+Vector((0,0,-.18))),tuple(p0+Vector((0,0,-.18)))],m('wall cap','#918b97'))
    screen_box(730,430,1115,780,24,3.4,cream,creamshade)
    roof_pts=[_wide_point(px,py,23) for px,py in [(635,446),(888,348),(1175,438),(1100,463)]]
    solids.poly(roof_pts,roof);solids.poly([roof_pts[0],roof_pts[1],roof_pts[1]+Vector((0,4,0)),roof_pts[0]+Vector((0,4,0))],roofshade)
    screen_box(1000,322,1120,394,26,2,cream,creamshade)
    solids.poly([_wide_point(px,py,25.9) for px,py in [(987,326),(1061,292),(1130,326)]],m('turret green roof','#537b6e'))
    screen_box(790,560,1040,780,23.9,.15,m('brick entry','#71383b'))
    for px in [813,879,945,1007]:screen_box(px,581,px+24,704,23.7,.03,m('entry windows','#254475'))
    for px in [755,805,855,905,955,1005,1055]:screen_box(px,459,px+22,525,23.7,.03,blue)
    # Tiered left stands and red aisle; batch spectators retain real head and
    # torso volume while avoiding thousands of object operators.
    clothes=[m('crowd white','#e0e3d3'),m('crowd mint','#78b7a3'),m('crowd cyan','#3c93ad'),m('crowd red','#b44a47'),m('crowd yellow','#d9b848'),m('crowd gray','#a7a5a7')]
    skins=[m('crowd skin light','#d8b08e'),m('crowd skin medium','#ad8062'),m('crowd hair','#4f4a4d')]
    for row in range(20):
        yy=20+row*.75;zz=-2.35+row*.43;right=-2.8-row*.44
        solids.box(((-23+right)/2,yy,zz-.13),(right+23,.74,.25),cream,creamshade,light)
        solids.box((right+.25,yy,zz+.04),(.50,.75,.10),red)
        for col in range(max(1,int((right+23)/.27))):
            x=-22.9+col*.27+rng.uniform(-.035,.035);z=zz+.29
            crowd.ellipsoid((x,yy,z+.12),(.075,.065,.09),[skins[(col+row)%2],skins[(col+row)%2],skins[2]],8,4)
            crowd.ellipsoid((x,yy+.015,z-.10),(.10,.06,.15),[clothes[(col+row*3)%6]]*3,8,4)
    # Vertical cream supports across the crowd and a blue front barrier.
    for px in [-40,170,370,570,775]:
        a=_wide_point(px,760,18.7);b=_wide_point(px,420 if px>300 else 245,18.7)
        solids.box(((a.x+b.x)/2,18.7,(a.z+b.z)/2),(.19,.25,b.z-a.z),light)
    screen_box(-200,752,850,796,18,.25,cream)
    screen_box(-200,751,850,762,17.9,.14,blue)
    for px in [80,275,735]:screen_box(px,447,px+16,764,18,.25,blue)
    # Yellow flag, its cloth kept as a real warped mesh.
    a=_wide_point(243,50,22);b=_wide_point(243,360,22)
    solids.cylinder(a,b,.032,metal,8)
    flagmat=m('flag yellow','#efc85c')
    for j in range(12):
        x0=111+(244-111)*j/12;x1=111+(244-111)*(j+1)/12
        def fp(px,py):
            p=_wide_point(px,py,21.8);p.y+=.08*math.sin((px-111)/133*math.tau);return tuple(p)
        solids.poly([fp(x0,61+5*math.sin(j/12*math.pi)),fp(x1,61+5*math.sin((j+1)/12*math.pi)),fp(x1,142-9*math.sin((j+1)/12*math.pi)),fp(x0,142-9*math.sin(j/12*math.pi))],flagmat)
    # Tree in front of the central building.
    trunk=m('tree trunk','#5b5548');treecols=[m('foliage shade','#486846'),m('foliage middle','#638c4a'),m('foliage light','#82a957')]
    a=_wide_point(922,754,15);b=_wide_point(920,520,15);solids.cylinder(a,b,.12,trunk,8)
    for i in range(25):
        px=918+rng.uniform(-104,99);py=501+rng.uniform(-55,75);p=_wide_point(px,py,14+rng.uniform(-1,2));rr=rng.uniform(.40,.72)
        foliage.ellipsoid(p,(rr,rr*.77,rr*1.12),treecols,12,6)
    # Winners' platform and steps, placed on the field in the near background.
    for x0,y0,x1,y1,dep in [(-105,856,212,965,4.2),(210,804,551,964,5.3),(548,891,814,960,6.3)]:
        screen_box(x0,y0,x1,y1,dep,1.2,blue,bluelight,cream)
        screen_box(x0+18,y0+15,x1-18,y1-15,dep-.015,.02,light)
        screen_box(x0,y0-5,x1,y0+3,dep-.04,1.15,m('platform yellow edge','#c5a952'))
    for i in range(2):screen_box(222+i*43,919+i*14,407+i*43,966+i*14,3.8-i*.1,.5,light,creamshade)
    # Equipment rack to the right: inclined bars plus opposing support legs.
    for i in range(6):
        top=_wide_point(1570+i*36,548,10);foot=_wide_point(1675+i*35,933,10)
        lines.add([top,foot],metal,.035)
    lines.add([_wide_point(1518,930,10),_wide_point(1585,774,10),_wide_point(1815,774,10)],metal,.035)
    lines.add([_wide_point(1578,774,10),_wide_point(1644,934,10)],metal,.035)
    # Scattered discus and weight plates are extruded rings, not flat images.
    plate=m('plate dark','#464959');plateface=m('plate face','#626375')
    for i,(px,py,r) in enumerate([(1282,978,42),(900,1005,45),(520,998,20),(76,1041,36)]):
        p=_wide_point(px,py,2+i*.6);rr=r*(WIDE_DISTANCE+p.y)/WIDE_FOCAL_PX
        solids.cylinder(p+Vector((0,0,-rr*.10)),p+Vector((0,-.10,0)),rr,plate,24,plateface)
    for builder in (solids,crowd,foliage):builder.finish()
    lines.finish()
    ctx['wide_background']=root
    return root


def _stroke_samples(points,count=36,closed=False):
    """Fixed-count Catmull-Rom polyline samples for native mesh deformation."""
    pp=[Vector(p) for p in points]
    if closed:pp=pp+[pp[0]]
    result=[]
    for j in range(count):
        u=j/(count-1)*(len(pp)-1);i=min(len(pp)-2,int(u));t=u-i
        p0=pp[max(0,i-1)];p1=pp[i];p2=pp[i+1];p3=pp[min(len(pp)-1,i+2)]
        result.append(H.hermite(p1,p2,(p2-p0)*.5,(p3-p1)*.5,t))
    return result


def _diagram_paths(frame):
    """Authored muscle/face/weight line paths, observed at source 420/450/480/500."""
    # All controls are measured in the 1920x1080 reference frame. Torso and
    # knees move with the lift; planted feet remain at y=780.
    head_y,shoulder_y,waist_y,hip_y,knee_y,knee_spread,hand_y,hand_spread,bar_bend=sample([
        (387,170,270,424,512,637,84,354,25,0),
        (420,170,270,424,512,637,84,354,25,0),
        (430,392,457,567,626,688,116,704,143,0),
        (438,392,457,567,626,688,116,704,143,0),
        (453,392,457,567,626,688,116,704,143,0),
        (480,290,359,476,553,662,91,621,143,42),
        (493,168,253,410,501,631,78,506,143,70),
        (503,168,253,410,501,631,78,506,143,70),
        (513,260,320,470,547,665,100,584,143,70),
        (516,392,457,567,626,688,116,704,143,70),
        (535,392,457,567,626,688,116,704,143,70)],frame)
    cx=1468;paths=[]
    def line(name,pts,width=2.2,closed=False,start=390,end=408):
        if start<=410 and name!='head':end=min(end,410)
        paths.append((name,pts,width*1.35,closed,start,end))
    def oval(name,x,y,rx,ry,start=390,end=408,width=2.3):
        line(name,[(x+rx*math.cos(j*math.tau/24),y+ry*math.sin(j*math.tau/24)) for j in range(24)],width,True,start,end)
    # Bald head with ear lobes and a broad moustache.
    line('head',[(cx-51,head_y+18),(cx-51,head_y-26),(cx-31,head_y-60),(cx+1,head_y-67),(cx+37,head_y-53),(cx+52,head_y-14),(cx+50,head_y+28),(cx+28,head_y+58),(cx-3,head_y+65),(cx-33,head_y+47)],2.5,True,400,410)
    oval('left ear',cx-53,head_y+8,8,19,397,412);oval('right ear',cx+54,head_y+8,8,19,397,412)
    line('neck left',[(cx-35,head_y+52),(cx-35,shoulder_y-26)],2.1,False,398,412)
    line('neck right',[(cx+35,head_y+52),(cx+35,shoulder_y-26)],2.1,False,398,412)
    line('moustache',[(cx-2,head_y+17),(cx-26,head_y+26),(cx-59,head_y+27),(cx-42,head_y+40),(cx-17,head_y+36),(cx,head_y+29),(cx+22,head_y+39),(cx+46,head_y+39),(cx+61,head_y+24),(cx+35,head_y+28),(cx+5,head_y+17)],2.5,True,405,418)
    line('nose',[(cx-3,head_y-8),(cx-8,head_y+13),(cx+3,head_y+16)],1.8,False,404,415)
    strained=438<=frame<491;worried=frame>=491
    for side in [-1,1]:
        ex=cx+side*22
        if strained:
            line('eye'+str(side),[(ex-side*13,head_y-19),(ex+side*12,head_y-3),(ex-side*10,head_y+5)],2.2,False,405,418)
            line('brow'+str(side),[(ex-side*15,head_y-38),(ex+side*14,head_y-27)],2.6,False,405,418)
        elif worried:
            oval('eye'+str(side),ex,head_y-6,12,17,405,418,1.8)
            oval('pupil'+str(side),ex,head_y-3,4,7,405,418,1.9)
            line('brow'+str(side),[(ex-side*14,head_y-31),(ex,head_y-41),(ex+side*10,head_y-35)],2.2,False,405,418)
        else:
            line('eye'+str(side),[(ex,head_y-8),(ex+1,head_y+5)],2.6,False,405,418)
            line('brow'+str(side),[(ex-11,head_y-25),(ex+11,head_y-24)],2.5,False,405,418)
    if strained:
        line('mouth',[(cx-27,head_y+42),(cx+29,head_y+42),(cx+23,head_y+56),(cx-24,head_y+56)],1.9,True,405,418)
        line('teeth middle',[(cx-24,head_y+49),(cx+25,head_y+49)],1.5,False,405,418)
        for i in range(5):line('tooth'+str(i),[(cx-20+i*10,head_y+42),(cx-19+i*10,head_y+55)],1.3,False,405,418)
    else:
        oval('mouth',cx,head_y+48,6 if worried else 11,7 if worried else 3,405,418,1.8)
    # Strongman tank, trapezius and large upper-arm contours.
    for side in [-1,1]:
        sx=cx+side*88;hx=cx+side*hand_spread
        clasp=1-ease((frame-420)/10)
        elbow_y=interp((shoulder_y+hand_y)/2+24,shoulder_y+127,clasp);elbow_x=cx+side*170
        line('shoulder'+str(side),[(cx+side*39,shoulder_y-28),(sx,shoulder_y-7),(cx+side*135,shoulder_y-4),(cx+side*161,shoulder_y+27),(cx+side*166,shoulder_y+65)],2.6,False,392,405)
        outer=[(cx+side*166,shoulder_y+65),(elbow_x+side*5,elbow_y),(hx+side*19,hand_y-18)]
        inner=[(cx+side*109,shoulder_y+66),(elbow_x-side*31,elbow_y-4),(hx-side*18,hand_y-20)]
        if clasp:
            # At F405..420 the forearms fold inward and the fists meet at the
            # sternum. The elbow is well below the fist, not beside it.
            folded_outer=[(cx+side*166,shoulder_y+65),(cx+side*174,shoulder_y+111),(cx+side*153,shoulder_y+142),(cx+side*114,shoulder_y+147),(hx+side*10,hand_y+21)]
            folded_inner=[(cx+side*109,shoulder_y+66),(cx+side*132,shoulder_y+85),(cx+side*91,hand_y+3),(hx+side*11,hand_y-8)]
            def morph_points(a,b):
                aa=_stroke_samples(a,len(b))
                return [(interp(p.x,q[0],clasp),interp(p.y,q[1],clasp)) for p,q in zip(aa,b)]
            outer=morph_points(outer,folded_outer);inner=morph_points(inner,folded_inner)
        line('arm outer'+str(side),outer,2.5,False,395,407)
        line('arm inner'+str(side),inner,2.3,False,395,407)
        line('bicep'+str(side),[(cx+side*164,shoulder_y+66),(cx+side*133,shoulder_y+77),(cx+side*109,shoulder_y+64)],2.1,False,401,411)
        line('deltoid'+str(side),[(sx,shoulder_y-7),(sx+side*15,shoulder_y+10),(sx+side*24,shoulder_y+34)],1.9,False,400,411)
        crease=[(elbow_x-side*15,elbow_y-7),(elbow_x-side*8,elbow_y+3),(elbow_x-side*15,elbow_y+13)]
        if clasp:
            folded=[(cx+side*120,shoulder_y+88),(cx+side*143,shoulder_y+92),(cx+side*130,shoulder_y+115),(cx+side*120,shoulder_y+88)]
            crease=morph_points(crease,folded)
        line('forearm crease'+str(side),crease,1.6,False,402,414)
        oval('fist'+str(side),hx,hand_y,18,23,405,410,2.3)
        for j in [-1,0,1]:line('fingers'+str(side)+str(j),[(hx+j*7,hand_y-13),(hx+j*7,hand_y+12)],1.6,False,406,410)
        line('torso side'+str(side),[(cx+side*110,shoulder_y+68),(cx+side*91,waist_y-15),(cx+side*100,hip_y-12)],2.4,False,395,408)
    line('tank neck',[(cx-74,shoulder_y-14),(cx-62,shoulder_y+39),(cx-31,shoulder_y+66),(cx,shoulder_y+76),(cx+34,shoulder_y+64),(cx+59,shoulder_y+37),(cx+73,shoulder_y-16)],2.5,False,398,412)
    line('belt top',[(cx-89,waist_y-18),(cx,waist_y-9),(cx+91,waist_y-18)],2.5,False,401,413)
    line('belt bottom',[(cx-92,waist_y+15),(cx,waist_y+25),(cx+94,waist_y+15)],2.5,False,402,414)
    line('belt buckle',[(cx-16,waist_y-10),(cx+17,waist_y-10),(cx+17,waist_y+23),(cx-16,waist_y+23)],2.0,True,405,418)
    line('shorts crotch',[(cx-25,hip_y-17),(cx,hip_y-3),(cx+26,hip_y-17)],2.3,False,397,410)
    for side in [-1,1]:
        kx=cx+side*knee_spread;ax=cx+side*77
        line('leg outer'+str(side),[(cx+side*97,hip_y-8),(kx+side*30,knee_y-33),(kx+side*27,knee_y+28),(ax+side*22,754)],2.5,False,393,407)
        line('leg inner'+str(side),[(cx+side*14,hip_y-8),(kx-side*28,knee_y-29),(kx-side*22,knee_y+30),(ax-side*22,754)],2.3,False,395,408)
        line('shorts hem'+str(side),[(cx+side*19,hip_y+43),(cx+side*55,hip_y+49),(cx+side*97,hip_y+39)],2.2,False,402,414)
        line('knee crease'+str(side),[(kx-side*18,knee_y-29),(kx,knee_y-13),(kx+side*18,knee_y-29)],1.8,False,402,414)
        line('shoe'+str(side),[(ax-23,753),(ax+19,753),(ax+35,772),(ax+35,781),(ax-40,781),(ax-43,776)],2.4,True,399,410)
    line('ground',[(1297,784),(1458,781),(1635,782)],2.1,False,391,405)
    # Bar appears while he stands; the plates materialise shortly before squat.
    bar_y=704 if frame<425 else hand_y
    line('bar',[(1095,bar_y+bar_bend),(1200,bar_y+bar_bend*.66),(1326,bar_y),(1468,bar_y),(1610,bar_y),(1736,bar_y+bar_bend*.66),(1840,bar_y+bar_bend)],2.5,False,416,430)
    for side in [-1,1]:
        for j in range(5):
            x=cx+side*(211+j*27);h=81-(20 if j==4 else 0)
            yy=bar_y+bar_bend*(abs(x-cx)-143)/(370-143)
            tilt=bar_bend/140*side
            pts=[]
            for a,b in [(-11,-h+8),(-7,-h),(9,-h),(13,-h+7),(13,h-8),(9,h),(-8,h),(-12,h-6)]:pts.append((x+a+b*tilt,yy+b))
            line('plate'+str(side)+'_'+str(j),pts,2.4,True,419+j,433+j)
    if frame>=491:
        for j in range(9):line('cuff correspondence dash'+str(j),[(735+j*48,507),(759+j*48,507)],2.1,False,491+j,498+j)
    return paths


def _chalk_material(label='line'):
    mat=H.material('C01 chalk white geometry '+label,'#f8fbef');n=mat.node_tree.nodes;l=mat.node_tree.links
    out=next(q for q in n if q.bl_idname=='ShaderNodeOutputMaterial');em=next(q for q in n if q.bl_idname=='ShaderNodeEmission')
    geo=n.new('ShaderNodeNewGeometry');noise=n.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=1300.;noise.inputs['Detail'].default_value=1.7
    l.new(geo.outputs['Position'],noise.inputs['Vector'])
    threshold=n.new('ShaderNodeMath');threshold.operation='GREATER_THAN';threshold.inputs[1].default_value=0. if label=='detached grains' else .34;l.new(noise.outputs['Fac'],threshold.inputs[0])
    fade=n.new('ShaderNodeMath');fade.operation='MULTIPLY';fade.name='C01 chalk opacity';fade.inputs[1].default_value=1;l.new(threshold.outputs[0],fade.inputs[0])
    trans=n.new('ShaderNodeBsdfTransparent');mix=n.new('ShaderNodeMixShader');l.new(fade.outputs[0],mix.inputs[0]);l.new(trans.outputs[0],mix.inputs[1]);l.new(em.outputs[0],mix.inputs[2]);l.new(mix.outputs[0],out.inputs[0])
    return mat,fade.inputs[1]


def _build_diagram(ctx):
    root=H.empty('C01 chalk exercise diagram',ctx['viewroot'])
    mat,fade=_chalk_material();ctx['animated_sockets'].append(fade)
    gritmat,gritfade=_chalk_material('detached grains');ctx['animated_sockets'].append(gritfade)
    # Union of all expression paths guarantees constant topology across poses.
    layout={}
    for frame in [405,420,438,480,500,513]:
        for entry in _diagram_paths(frame):layout.setdefault(entry[0],entry)
    objects={};count,around=36,6
    faces=[]
    for j in range(count-1):
        base=j*2*around
        for k in range(around):faces.append((base+k,base+(k+1)%around,base+around+(k+1)%around,base+around+k))
    for name,entry in layout.items():
        # Independent short tube sections can disappear without leaving a
        # long connector triangle between surviving points of a stroke.
        obj=H.mesh_object('C01 chalk '+name,[(0,0,0)]*((count-1)*2*around),faces,mat,root)
        objects[name]=obj;ctx['deform_meshes'].append(obj)
    # Grains detach from actual authored chalk paths. A uniform rectangle of
    # random specks does not preserve the strongman's dissolving silhouette.
    rng=random.Random(405420);vertices=[];faces=[];particles=[]
    anchor_paths={entry[0]:entry for entry in _diagram_paths(510)}
    anchor_samples={name:_stroke_samples(entry[1],count,entry[3]) for name,entry in anchor_paths.items()}
    names=list(anchor_samples);lengths=[sum((b-a).length for a,b in zip(anchor_samples[name],anchor_samples[name][1:])) for name in names]
    for name in rng.choices(names,weights=lengths,k=6500):
        t=rng.random();j=min(count-2,int(t*(count-1)));u=t*(count-1)-j
        anchor=anchor_samples[name][j].lerp(anchor_samples[name][j+1],u)
        start=len(vertices);vertices.extend([(0,0,0)]*4);faces.append((start,start+1,start+2,start+3))
        particles.append((name,t,rng.uniform(.9,2.7),rng.random(),rng.uniform(-1,1),rng.uniform(-1,1),anchor.y,rng.uniform(-3.8,3.8)))
    grit=H.mesh_object('C01 chalk moving grains',vertices,faces,gritmat,root);ctx['deform_meshes'].append(grit)
    # A transparent blue-dark scrim follows the diagram side of the source.
    scrim=H.material('C01 diagram blue scrim','#233e79');n=scrim.node_tree.nodes;l=scrim.node_tree.links
    out=next(q for q in n if q.bl_idname=='ShaderNodeOutputMaterial');em=next(q for q in n if q.bl_idname=='ShaderNodeEmission')
    tr=n.new('ShaderNodeBsdfTransparent');mix=n.new('ShaderNodeMixShader');mix.inputs[0].default_value=.0
    l.new(tr.outputs[0],mix.inputs[1]);l.new(em.outputs[0],mix.inputs[2]);l.new(mix.outputs[0],out.inputs[0])
    p=[tuple(_wide_point(x,y,6)) for x,y in [(660,-300),(2200,-300),(2200,1000),(660,1000)]]
    coord=n.new('ShaderNodeTexCoord');separate=n.new('ShaderNodeSeparateXYZ');l.new(coord.outputs['Generated'],separate.inputs[0])
    soft=n.new('ShaderNodeValToRGB');soft.color_ramp.elements[0].position=.05;soft.color_ramp.elements[1].position=.45;soft.color_ramp.interpolation='EASE';l.new(separate.outputs['X'],soft.inputs[0])
    amount=n.new('ShaderNodeMath');amount.operation='MULTIPLY';amount.inputs[1].default_value=0.;l.new(soft.outputs[0],amount.inputs[0]);l.new(amount.outputs[0],mix.inputs[0])
    veil=H.patch('C01 diagram backdrop tint',p,scrim,ctx['viewroot'])
    ctx['animated_sockets'].append(amount.inputs[1])
    ctx['diagram']={'root':root,'objects':objects,'layout':layout,'count':count,'around':around,'fade':fade,'grit_fade':gritfade,'grit':grit,'particles':particles,'anchor_samples':anchor_samples,'veil':veil,'veil_factor':amount.inputs[1]}


def _evaluate_diagram(ctx,frame):
    d=ctx['diagram'];paths={p[0]:p for p in _diagram_paths(frame)}
    dissolve=ease((frame-506)/13);d['fade'].default_value=1.
    d['grit_fade'].default_value=1-ease((frame-520)/6)
    d['veil_factor'].default_value=.23*ease((frame-387)/20)*(1-ease((frame-513)/13))
    H.set_visible(d['root'],frame<528);H.set_visible(d['veil'],frame<528)
    samples={}
    for name,obj in d['objects'].items():
        entry=paths.get(name);H.set_visible(obj,entry is not None and frame<520)
        if entry is None:entry=d['layout'][name]
        _,pts,width,closed,start,end=entry;progress=ease((frame-start)/max(1,end-start))
        centers=_stroke_samples(pts,d['count'],closed);samples[name]=centers
        anchor=d['anchor_samples'].get(name,centers)
        for j,(a,b) in enumerate(zip(centers,centers[1:])):
            direction=(b-a).normalized();sideways=Vector((-direction.y,direction.x))
            yy=(anchor[j].y+anchor[j+1].y)*.5
            facial=name=='head' or any(name.startswith(label) for label in ('eye','pupil','brow','nose','mouth','moustache','left ear','right ear'))
            torso=name.startswith(('neck','shoulder','arm outer','arm inner','bicep','deltoid','forearm','torso side','tank neck','belt'))
            # Source F513 keeps the head and torso drawing readable while the
            # plates and legs have already scattered. Upper-body pieces break
            # later; the cloud of detached grains does not erase the torso early.
            start_break=506+(790-yy)*.013+(2. if facial else 2.5 if torso else 0.)
            destruction=ease((frame-start_break)/4)
            seed=(math.sin(j*12.9898+sum(ord(c) for c in name)*.78233)*43758.5453)%1
            rr=width*(.87+.13*math.sin(j*7.13+len(name)))
            visible=(j/(d['count']-1)<=progress and (destruction==0 or destruction<seed) and frame<520)
            if not visible:rr=0.
            # Hairline gaps emerge before pieces detach, rather than fading
            # an intact continuous drawing until the release frame.
            inset=.22*destruction
            ends=[a.lerp(b,inset),b.lerp(a,inset)]
            for end,p in enumerate(ends):
                for k in range(d['around']):
                    angle=k*math.tau/d['around'];q=p+sideways*(math.cos(angle)*rr)
                    w=_wide_point(q.x,q.y,-.40+math.sin(angle)*rr*(15.6/WIDE_FOCAL_PX))
                    obj.data.vertices[j*2*d['around']+end*d['around']+k].co=w
        obj.data.update()
    for i,(name,t,r,seed,wind_x,wind_y,anchor_y,jitter) in enumerate(d['particles']):
        centers=samples.get(name,d['anchor_samples'][name]);j=min(d['count']-2,int(t*(d['count']-1)));u=t*(d['count']-1)-j
        p=centers[j].lerp(centers[j+1],u)
        entry=paths.get(name,d['layout'].get(name));progress=ease((frame-entry[4])/max(1,entry[5]-entry[4]))
        drawing=frame<433 and .005<progress<.995 and abs(t-progress)<.17 and seed<.6
        release=506+(790-anchor_y)*.013+seed*2-1
        age=max(0,frame-release);detached=frame>=release
        drift=age*(.75+seed*1.6)
        sx=p.x+jitter+drift*wind_x*1.6;sy=p.y+jitter*.6+drift*wind_y
        rr=r*(.65+.35*seed) if (drawing or detached) and frame<526 else 0
        for j,(dx,dy) in enumerate([(0,-1),(1,0),(0,1),(-1,0)]):d['grit'].data.vertices[i*4+j].co=_wide_point(sx+dx*rr,sy+dy*rr,-.38)
    d['grit'].data.update()


def _wide_hand(ctx,frame):
    """Grip and opening are separate from the cuff's falling trajectory."""
    from mathutils import Matrix
    rig=ctx['mainhand'];opening=ease((frame-517)/2);dy=-22*ease((frame-450)/62)
    rig['root'].location=(0,0,0);rig['root'].rotation_euler=(0,0,0);rig['root'].scale=(1,1,1)
    rig['distal'].rotation_euler=(0,0,0);ctx['wristroot'].location=(0,0,0);ctx['wristroot'].rotation_euler=(0,0,0)
    rig['palm'].location=(0,0,0);rig['palm'].scale=(1,1,1)
    bpy.context.view_layer.update()
    def w(p,depth=-.70):return _wide_point(p[0],p[1]+dy,depth)
    # A continuous dorsal loft widens gradually from the narrow wrist into
    # the knuckles. It also covers the finger roots, avoiding floating forks.
    sections=[(355,399,0,-45,.22),(406,389,0,-58,.27),(468,379,6,-56,.30),(535,369,16,-57,.30),(604,378,24,-69,.27),(667,405,25,-58,.24)]
    palm=rig['palm'];around=32
    for k,(cx,cy,dx,dy2,depth) in enumerate(sections):
        for j in range(around):
            a=math.tau*j/around;c=math.copysign(abs(math.cos(a))**.88,math.cos(a));ss=math.sin(a)
            palm.data.vertices[k*around+j].co=w((cx+dx*c,cy+dy2*c),-.70+depth*ss)
    palm.data.update()
    for v,src in zip(rig['palm_ink'].data.vertices,palm.data.vertices):v.co=src.co+src.normal*.016
    rig['palm_ink'].data.update()
    def tube_pose(tube,pts,rr,rounded=True,depth=-.70):
        tube['radii']=rr;tube['thickness']=.023 if not rounded else .018;inv=tube['object'].matrix_world.inverted();pp=[inv@w(p,depth) for p in pts]
        if rounded:rounded_finger(tube,pp[0],pp[1],pp[-1],pp[2] if len(pp)==4 else None)
        else:H.update_tube(tube,*pp)
    tube_pose(rig['forearm'],[(350,400),(132,425),(-250,446)],(.22,.40,.46),False)
    tube_pose(rig['wrist'],[(341,402),(382,398),(428,388)],(.21,.24,.27),False)
    closed=[[(584,333),(638,365),(659,410),(626,455)],[(614,340),(679,387),(685,433),(649,476)],[(647,364),(709,408),(705,449),(674,484)],[(671,388),(735,426),(723,459),(695,478)]]
    partial=[[(584,333),(680,344),(779,372),(842,413)],[(614,340),(685,365),(752,402),(800,438)],[(647,364),(709,396),(735,432),(735,461)],[(671,388),(720,414),(723,453),(700,477)]]
    opened=[[(583,352),(684,340),(774,324),(844,326)],[(609,375),(700,365),(783,350),(849,354)],[(635,393),(713,387),(779,379),(816,387)],[(652,410),(705,409),(754,405),(783,418)]]
    finger_weights=[]
    for i,finger in enumerate(rig['fingers']):
        # F517 still grips the rim. At F518 the index and middle fingers
        # already reach forward while the two outer fingers finish unfolding.
        amount=ease((frame-(517+.15*i))/(1.+.15*i));finger_weights.append(amount)
        # In the source's one-frame opening pose the longer fingers have
        # reached forward but their tips still bend down. They straighten on
        # the next frame; a direct blend to the flat end pose makes a fan.
        reach=ease(frame-517);straighten=ease(frame-518)
        reached=[(interp(a[0],b[0],reach),interp(a[1],b[1],reach)) for a,b in zip(closed[i],partial[i])]
        pts=[(interp(a[0],b[0],straighten),interp(a[1],b[1],straighten)) for a,b in zip(reached,opened[i])]
        base_rr=(.087,.086,.075) if i<2 else (.081,.079,.066)
        open_rr=(.082,.076,.062) if i<2 else (.074,.068,.055) if i==2 else (.066,.060,.050)
        rr=tuple(interp(a,b,amount) for a,b in zip(base_rr,open_rr))
        tube_pose(finger['tube'],pts,rr,depth=-.87-i*.025)
        H.set_visible(rig['nails'][i],False)
    ctx['wide_finger_open_weights']=finger_weights
    # Three narrow surface ribbons follow the actual finger tubes. They mark
    # the skin creases between adjoining extended fingers instead of merging
    # the hand into one unbroken white shape.
    for i,(ribbon,finger) in enumerate(zip(ctx['wide_finger_seams'],rig['fingers'][1:])):
        tube=finger['tube'];obj=tube['object'];around=tube['around'];count=tube['count']
        centers=[sum((obj.data.vertices[j*around+k].co for k in range(around)),Vector())/around for j in range(count)]
        transform=ctx['viewroot'].matrix_world.inverted()@obj.matrix_world
        H.set_visible(ribbon,finger_weights[i+1]>.3)
        for k,j in enumerate(range(4,16)):
            tangent=(centers[min(j+1,count-1)]-centers[max(0,j-1)]).normalized()
            normal=Vector((0,-.95,.35));normal=(normal-tangent*normal.dot(tangent)).normalized()
            radius=sum((obj.data.vertices[j*around+l].co-centers[j]).length for l in range(around))/around
            p=centers[j]+normal*(radius+.005)
            width=.0068*math.sin(math.pi*(k+.3)/12)*finger_weights[i+1]
            side=tangent.cross(normal).normalized()*width
            ribbon.data.vertices[k*2].co=transform@(p-side);ribbon.data.vertices[k*2+1].co=transform@(p+side)
        ribbon.data.update()
    thumb_closed=[(548,434),(567,477),(604,501)]
    thumb_open=[(548,434),(574,465),(616,493)]
    tpts=[(interp(a[0],b[0],opening),interp(a[1],b[1],opening)) for a,b in zip(thumb_closed,thumb_open)]
    tube_pose(rig['thumb'],tpts,(.115,.104,.087),depth=-1.0)
    mid,tip=w(tpts[1],-1),w(tpts[2],-1);direction=(tip-mid).normalized();normal=Vector((0,-1,0));side=normal.cross(direction).normalized()
    nail=rig['thumb_nail'];nail.location=tip-direction*.08+normal*.086
    nail.scale=(.83,1,.80);nail.rotation_euler=Matrix((side,normal,direction)).transposed().to_euler();H.set_visible(nail,True)
    for obj in ctx['deform_meshes']:obj.color=(1,1,1,1)
    return opening


def _build_wide(ctx):
    ctx['animated_sockets']=[]
    _wide_background(ctx);_build_diagram(ctx)
    lever=H.empty('C01 wide free latch pivot',ctx['front'],(-2.02,-.02,.05))
    H.box('C01 wide free latch lever',(-.40,-.04,0),(.80,.13,.24),ctx['metal'],lever,.035,.016)
    H.box('C01 wide latch inset',(-.40,-.115,0),(.60,.015,.12),ctx['letters'],lever,.008,.004)
    for zz in [-.19,.19]:H.sphere('C01 wide latch barrel',(-.02,-.01,zz),(.14,.13,.10),ctx['metal'],lever,.009,16,10)
    ctx['wide_lever']=lever
    crease=H.material('C01 extended finger crease','#62586f');seams=[]
    for i in range(3):
        mesh=H.mesh_object('C01 extended finger seam '+str(i),[(0,0,0)]*24,[(2*j,2*j+1,2*j+3,2*j+2) for j in range(11)],crease,ctx['viewroot'])
        seams.append(mesh);ctx['deform_meshes'].append(mesh)
    ctx['wide_finger_seams']=seams
    ctx['wide_objects']=_descendants(ctx['wide_background'])+_descendants(ctx['diagram']['root'])+[ctx['diagram']['veil']]+_descendants(ctx['wide_lever'])+seams
    for o in ctx['wide_objects']:o.hide_render=True;o.hide_viewport=True


def _evaluate_wide(ctx,frame):
    camera=ctx['camera'];camera.location=(0,-WIDE_DISTANCE,0);camera.rotation_euler=(math.pi/2,0,0)
    camera.data.lens=64;camera.data.dof.use_dof=True;camera.data.dof.aperture_fstop=.75
    ctx['viewroot'].location=(0,0,0);ctx['viewroot'].rotation_euler=(0,0,0)
    ctx['skin_fill_vector'].inputs[1].default_value=(0,-1,0);ctx['skin_fill_strength'].inputs[1].default_value=.45
    set_ramp_colors(ctx['skin'],H.rgba('#fffdfb'),H.rgba('#aaa1c3'))
    set_ramp_colors(ctx['metal'],H.rgba('#696b73'),H.rgba('#4b4c57'))
    set_ramp_colors(ctx['letters'],H.rgba('#d4d4cb'),H.rgba('#82838a'))
    H.set_visible(ctx['wide_background'],True);H.set_visible(ctx['helper']['root'],False);H.set_visible(ctx['glint'],False)
    ctx['wide_background'].location.z=.12*ease((frame-450)/62)
    fall=max(0,frame-525)
    ctx['cuffroot'].location=(-1.61636208,.0,.067881978+.095*ease((frame-450)/62)-(.48*fall+.025*fall*fall))
    ctx['cuffroot'].rotation_euler=tuple(math.radians(v) for v in (.451643,79.765534,66.299914+.2*fall))
    ctx['cuffroot'].scale=(.74691515,)*3
    ctx['front'].rotation_euler=(0,0,math.radians(138.920591+.10*fall))
    ctx['front'].scale=(1,.84,1);ctx['rear'].scale=(1,.76,1)
    ctx['rear'].rotation_euler=(0,0,0);ctx['latchroot'].rotation_euler=(0,math.radians(78),0)
    H.set_visible(ctx['cuffroot'],frame<531)
    H.set_visible(ctx['glint'],False);H.set_visible(ctx['latchroot'],False)
    # Main hand opens at 518/519; no root motion follows the falling weight.
    opening=_wide_hand(ctx,frame)
    _evaluate_diagram(ctx,frame)
    for i,(obj,velocity,seed) in enumerate(ctx['dust']):
        age=((frame-387+i*2)%49)/30
        H.set_visible(obj,frame<531 and age<.72)
        obj.location=_wide_point(620+velocity[0]*300,700+age*280,0)
        obj.rotation_euler=(age*5+i*.7,age*3,age*6);obj.scale=(.65,.65,.65)
    bpy.context.view_layer.update()
    return {'source_frame':frame,'coverage':'wide hand, exercise diagram and release','hand_open_weight':opening,'individual_finger_open_weights':ctx['wide_finger_open_weights'],'fall_start_source_frame':526,'fall_frame_age':fall,
            'visual_approved':False,'contact_status':'source-conformed grip, visual review required'}


def _build_cuff_base():
    ctx=_build_closeup()
    ctx['close_base_transform']={o.name:(tuple(o.location),tuple(o.rotation_euler),tuple(o.scale)) for o in ctx['transform_objects']}
    ctx['close_tube_config']=[(tube,tuple(tube['radii']),tube['thickness']) for rig in (ctx['mainhand'],ctx['helper']) for tube in [rig['forearm'],rig['wrist'],rig['thumb']]+[f['tube'] for f in rig['fingers']]]
    protected={q.name for q in _descendants(ctx['viewroot'])}|{ctx['camera'].name}
    ctx['close_background']=[o for o in bpy.context.scene.objects if o.name not in protected]
    _build_wide(ctx)
    ctx['extended']=True;ctx['range']=[308,536];ctx['coverage_status']='CLOSEUP_FROZEN_WIDE_UNREVIEWED'
    ctx['extended_visibility_objects']=ctx['close_background']+ctx['wide_objects']+_descendants(ctx['cuffroot'])+_descendants(ctx['mainhand']['root'])
    ctx['extended_visibility_cache']={}
    evaluate(ctx,FIRST)
    return ctx


def _bake_all(ctx,blender_frame):
    result=_bake_closeup(ctx,blender_frame)
    for socket in ctx.get('animated_sockets',[]):socket.keyframe_insert(data_path='default_value',frame=blender_frame)
    cache=ctx.get('extended_visibility_cache',{})
    for o in ctx.get('extended_visibility_objects',[]):
        state=(o.hide_render,o.hide_viewport)
        if cache.get(o.name)!=state:
            o.keyframe_insert(data_path='hide_render',frame=blender_frame);o.keyframe_insert(data_path='hide_viewport',frame=blender_frame)
            cache[o.name]=state
    for field in ('use_dof','aperture_fstop','focus_distance'):ctx['camera'].data.dof.keyframe_insert(data_path=field,frame=blender_frame)
    ctx['camera'].data.keyframe_insert(data_path='clip_end',frame=blender_frame)
    if 'wide_background' in ctx:
        ctx['wide_background'].keyframe_insert(data_path='location',frame=blender_frame)
    return result


def finalize(ctx):
    _finalize_closeup(ctx)
    for action in bpy.data.actions:
        for curve in _action_curves(action):
            if curve.data_path.endswith(('hide_render','hide_viewport','use_dof')):
                for k in curve.keyframe_points:k.interpolation='CONSTANT'
    return ctx


def _impact_projection():
    eye=Vector((0,-150,25));target=Vector((0,0,0));rot=(target-eye).to_track_quat('-Z','Y').to_matrix();focal=1920*50/36
    def ground(px,py,z=0):
        ray=rot@Vector(((px-960)/focal,(540-py)/focal,-1))
        return eye+ray*((z-eye.z)/ray.z)
    def pixel_at_depth(px,py,distance):
        return eye+rot@Vector(((px-960)*distance/focal,(540-py)*distance/focal,-distance))
    return eye,target,rot,ground,pixel_at_depth


def _impact_material(ctx,name,color,shade=None):
    m=H.material('C01 impact '+name,color,shade);n=m.node_tree.nodes;l=m.node_tree.links
    em=next(q for q in n if q.bl_idname=='ShaderNodeEmission');source=em.inputs['Color'].links[0].from_socket if em.inputs['Color'].is_linked else None
    base=n.new('ShaderNodeRGB');base.outputs[0].default_value=H.rgba(color)
    original=source or base.outputs[0]
    bw=n.new('ShaderNodeRGBToBW');l.new(original,bw.inputs[0])
    ramp=n.new('ShaderNodeValToRGB');ramp.color_ramp.interpolation='CONSTANT'
    ramp.color_ramp.elements[0].position=.06;ramp.color_ramp.elements[0].color=H.rgba('#26223f')
    ramp.color_ramp.elements[1].position=.20;ramp.color_ramp.elements[1].color=H.rgba('#beb69d')
    ramp.color_ramp.elements.new(.55).color=H.rgba('#f1eed4');l.new(bw.outputs[0],ramp.inputs[0])
    mix=n.new('ShaderNodeMixRGB');mix.inputs[0].default_value=0;l.new(original,mix.inputs[1]);l.new(ramp.outputs[0],mix.inputs[2]);l.new(mix.outputs[0],em.inputs['Color'])
    ctx['impact_flash_sockets'].append(mix.inputs[0]);ctx['animated_sockets'].append(mix.inputs[0])
    return m


def _build_impact(ctx):
    from assets.environment_helpers import Batch,Lines
    coll=bpy.context.collection;root=H.empty('C01 impact stadium root');ctx['impact_flash_sockets']=[]
    M=lambda n,c,s=None:_impact_material(ctx,n,c,s)
    grass=M('grass','#8ab649','#688e43');cream=M('stone sun','#e6d4b3');stone=M('stone shade','#d6c6a8')
    red=M('track red','#b54e48');linewhite=M('painted line','#e3e3b8');blue=M('stand blue','#254e87');ink=M('dark steel','#3a4354')
    arch=Batch('C01 high stadium architecture',coll,root);crowd=Batch('C01 high stadium crowd',coll,root);land=Batch('C01 town trees and mountains',coll,root)
    lines=Lines('C01 impact field lines and rails',coll,root)
    eye,target,rot,ground,pdepth=_impact_projection();ctx['impact_base_camera']=(eye,target)
    arch.box((0,230,-.12),(750,750,.24),grass)
    # The running oval is reconstructed as an authored ground curve from the
    # supplied high-wide image, not as a texture or traced raster layer.
    center_pixels=[(2700,640),(1990,460),(1570,407),(1220,399),(900,422),(650,469),(480,537),(465,597),(550,675),(755,774),(1080,923),(1490,1080),(2130,1290),(2800,1080)]
    centers=_stroke_samples(center_pixels,160,True);path=[ground(p.x,p.y,.025) for p in centers]
    directions=[]
    for i,p in enumerate(path):
        tangent=(path[(i+1)%len(path)]-path[(i-1)%len(path)]).normalized();directions.append(Vector((-tangent.y,tangent.x,0)))
    trackwidth=7.9
    for i in range(len(path)-1):
        arch.poly([path[i]-directions[i]*trackwidth/2,path[i+1]-directions[i+1]*trackwidth/2,path[i+1]+directions[i+1]*trackwidth/2,path[i]+directions[i]*trackwidth/2],red)
    for lane in range(8):lines.add([p+v*(lane/7-.5)*trackwidth+Vector((0,0,.018)) for p,v in zip(path,directions)],linewhite,.035)
    arch.poly([ground(px,py,.068) for px,py in [(1005,647),(1245,609),(1750,651),(2180,767),(2200,1140),(1440,902)]],M('stand shadow green','#427b5a'))
    # Field markings, runway and sports apparatus.
    for a,b in [((610,550),(1930,645)),((690,600),(1960,720)),((750,620),(1800,1075)),((1120,470),(1850,870)),((850,690),(1890,910)),((975,447),(1320,535))]:
        lines.add([ground(*a,.06),ground(*b,.06)],linewhite,.028)
    arch.poly([ground(x,y,.055) for x,y in [(990,458),(1026,449),(1369,532),(1325,540)]],red)
    poleblue=M('pole blue','#2b5c9c')
    for px,py,h in [(1105,487,11.5),(1170,494,11.2)]:
        p=ground(px,py);arch.cylinder(p,p+Vector((0,0,h)),.085,ink,10);arch.cylinder(p,p+Vector((0,0,1.9)),.19,poleblue,10)
    # Cream perimeter wall. Blocks are individually colored volumetric masonry.
    wl=ground(105,470);wr=ground(1240,359);along=wr-wl;up=Vector((0,0,1));wallh=10.6
    rng=random.Random(536584)
    for row in range(5):
        for col in range(30):
            a=wl+along*(col/30)+up*(row*wallh/5);b=wl+along*((col+1)/30)+up*((row+1)*wallh/5)
            mat=cream if rng.random()>.28 else stone
            arch.poly([a,Vector((b.x,b.y,a.z)),b,Vector((a.x,a.y,b.z))],mat)
            lines.add([a,Vector((b.x,b.y,a.z))],stone,.018)
            lines.add([a,Vector((a.x,a.y,b.z))],stone,.014)
    arch.poly([wl+up*wallh,wr+up*wallh,wr+up*wallh+Vector((0,1.1,0)),wl+up*wallh+Vector((0,1.1,0))],cream)
    ctx['impact_wall']=(wl,wr,wallh)
    # Scoreboard is a physical LED grid, speakers, blue frame and steel rail.
    board_anchor=ground(778,270,10.9)
    # Horizontal board axis follows the perimeter wall, preserving depth.
    axis=(wr-wl).normalized();normal=Vector((-axis.y,axis.x,0));normal=normal if normal.y<0 else -normal
    boardroot=H.empty('C01 scoreboard',root,board_anchor);boardroot.rotation_euler.z=math.atan2(axis.y,axis.x)
    board=Batch('C01 scoreboard case and LED lenses',coll,boardroot)
    screen=M('scoreboard navy','#233a5c');frameblue=M('scoreboard blue','#244b93');bulb=M('scoreboard lit gold','#ecd383');unlit=M('scoreboard unlit LED','#2d4669')
    bw,bh=22.8,10.8;board.box((0,0,bh/2),(bw,1.2,bh),frameblue,ink,cream);board.box((0,-.66,bh/2),(bw-1.2,.10,bh-1.0),screen)
    board.box((0,0,bh+.1),(bw+.65,1.5,.23),cream)
    # Source pictogram: rectangular weight with two slots, centre hole and feet.
    def litmask(c,r):
        c-=7;r-=5
        if 0<=c<24 and 0<=r<14:
            if r in (0,1,12,13):return True
            if c in (5,6,17,18) and 3<=r<=11:return False
            if (c-12)**2+(r-7)**2<3:return False
            return 1<=c<=22
        if 14<=r<=18:return (3<=c<=8 or 15<=c<=20) and not(r==18 and c in (3,8,15,20))
        return False
    nx,ny=67,30
    for row in range(ny):
        for col in range(nx):
            x=-(bw-1.6)/2+col*(bw-1.6)/(nx-1);z=bh-.8-row*(bh-1.6)/(ny-1)
            board.ellipsoid((x,-.735,z),(.112,.033,.117),[bulb if litmask(col,row) else unlit]*3,6,4)
    for side in [-1,1]:
        for k in range(4):board.box((side*(bw/2+.9),.0,2.25+k*1.75),(1.5,1.2,1.6),ink)
    board.finish()
    rail=Lines('C01 scoreboard railing',coll,boardroot)
    rail.add([(-bw/2,-1.4,.38),(bw/2,-1.4,.38)],cream,.045)
    for x in range(-11,12,2):rail.add([(x,-1.4,0),(x,-1.4,.52)],cream,.035)
    rail.finish()
    for side,col in [(-1,'#eee0af'),(1,'#2e59b0')]:
        flagroot=H.empty('C01 scoreboard flag '+str(side),boardroot,(side*(bw/2+4),0,0))
        f=Batch('C01 scoreboard flag mesh '+str(side),coll,flagroot);f.cylinder((0,0,0),(0,0,14.0),.045,cream,8)
        fm=M('flag '+str(side),col)
        for j in range(12):
            x0=-4.5+j*.375;x1=x0+.375
            f.poly([(x0,math.sin(j/12*math.tau)*.15,13.7),(x1,math.sin((j+1)/12*math.tau)*.15,13.7),(x1,math.sin((j+1)/12*math.tau)*.15,11.0),(x0,math.sin(j/12*math.tau)*.15,11.0)],fm)
        f.finish()
    ctx['scoreboard_root']=boardroot;ctx['scoreboard_center']=board_anchor+Vector((0,0,bh/2))
    # Village beyond stadium, with rows of real pitched-roof houses and trees.
    housecols=[M('house cream','#e4d8be'),M('house rose','#caa79c'),M('house gray','#c1c6c6')];roofs=[M('roof terracotta','#ad6f65'),M('roof slate','#697782')]
    treecols=[M('tree dark','#638d6e'),M('tree mid','#8bb27d'),M('tree light','#a1c88d')]
    for i in range(42):
        base=ground(rng.uniform(-400,2450),rng.uniform(225,310));base.y+=rng.uniform(8,50);w=rng.uniform(2.8,5.0);h=rng.uniform(3.0,5.0)
        land.box(base+Vector((0,0,h/2)),(w,3.6,h),housecols[i%3],housecols[(i+1)%3])
        top=base+Vector((0,0,h));land.poly([top+Vector((-w*.6,-2.1,0)),top+Vector((w*.6,-2.1,0)),top+Vector((w*.6,0,2.7)),top+Vector((-w*.6,0,2.7))],roofs[i%2])
        land.poly([top+Vector((-w*.6,0,2.7)),top+Vector((w*.6,0,2.7)),top+Vector((w*.6,2.1,0)),top+Vector((-w*.6,2.1,0))],roofs[(i+1)%2])
        for j in range(3):land.box(base+Vector(((-1+j)*w*.27,-1.82,h*.60)),(.38,.04,.76),screen)
        treebase=base+Vector((rng.uniform(-6,6),rng.uniform(-6,6),0));land.cylinder(treebase,treebase+Vector((0,0,4)),.13,ink,6)
        land.ellipsoid(treebase+Vector((0,0,5.7)),(2.0,1.8,3.0),treecols,10,5)
    # Large school behind the right edge of the cream wall.
    sb=ground(1284,344);sb.y+=6;land.box(sb+Vector((0,0,6)),(23,14,12),housecols[0],housecols[2])
    roofmat=M('school roof','#65717c');top=sb+Vector((0,0,12))
    land.poly([top+Vector((-13,-8,0)),top+Vector((13,-8,0)),top+Vector((10,0,5)),top+Vector((-10,0,5))],roofmat)
    for row in range(2):
        for col in range(10):land.box(sb+Vector((-10+col*2.2,-7.04,3+row*4)),(.7,.03,1.25),screen)
    for k in range(5):land.ellipsoid(sb+Vector((10+k*.8,-8,9+k*.4)),(2.5,1.6,2),treecols,12,6)
    # Distant rolling hills have real low-frequency mesh profiles.
    hill=M('hills haze','#adc7cc');sky=M('sky horizon','#b8ddea')
    land.box((0,640,120),(1300,2,260),sky)
    for k in range(2):
        pts=[]
        for i in range(30):
            x=-260+i*18;z=16+9*math.sin(i*.30+k)+4*math.sin(i*.81)
            pts.append((x,480+k*25,z))
        land.poly([(-280,480+k*25,-4)]+pts+[(300,480+k*25,-4)],hill)
    # Crowds use volumetric school-uniform bodies, heads, legs and bent arms.
    white=M('crowd ivory shirt','#e4e0ce');teal=M('crowd teal pants','#63aa96');cyan=M('crowd cyan shirt','#3999b7');ochre=M('crowd mustard','#d3af3e');scarlet=M('crowd scarlet','#b54c4c');navy=M('crowd navy','#3e5372')
    clothing=[white,white,teal,cyan,ochre,scarlet];hair=[M('crowd brown hair','#6a5349'),M('crowd black hair','#3c3c4c')];skin=[M('crowd light skin','#d2ac8b'),M('crowd medium skin','#af8365')]
    def person(x,y,z,index,scale=1):
        h=1.64*scale;shirt=clothing[index%len(clothing)];c=Vector((x,y,z));head=c+Vector((0,0,h*.90))
        crowd.ellipsoid(head,(.15*scale,.14*scale,.19*scale),[skin[index%2],skin[index%2],hair[index%2]],8,4)
        crowd.ellipsoid(c+Vector((0,0,h*.61)),(.24*scale,.15*scale,.31*scale),[shirt]*3,8,4)
        for side in [-1,1]:
            crowd.cylinder(c+Vector((side*.12*scale,0,.15*scale)),c+Vector((side*.115*scale,0,.74*scale)),.105*scale,teal if index%4 else navy,6)
            shoulder=c+Vector((side*.22*scale,0,h*.74));elbow=c+Vector((side*.36*scale,-.12*scale,h*.60));handpoint=c+Vector((side*.34*scale,-.28*scale,h*.77))
            crowd.cylinder(shoulder,elbow,.075*scale,shirt,6);crowd.cylinder(elbow,handpoint,.061*scale,skin[index%2],6)
    # Foreground grandstand follows the lower diagonal edge of the track.
    for row in range(42):
        py=435+row*28;right=1.88*(py-390)-15;z=row*.50
        a=ground(-900,py,z);b=ground(right,py,z);c=ground(right+53,py+29,z+.50);d=ground(-900,py+29,z+.50)
        arch.poly([a,b,c,d],blue)
        spacing=17.5+row*.62;cols=max(1,int((right+900)/spacing))
        for col in range(cols):
            if col%20 in (0,1):continue
            px=-890+col*spacing+rng.uniform(-2,2);point=ground(px,py+rng.uniform(-2,2),z+.04)
            camera_depth=(point-eye).dot((target-eye).normalized())
            desired_pixels=25+row*2.2;scale=desired_pixels*camera_depth/(2666.66667*.9864*1.64)
            person(point.x,point.y,point.z,rng.randrange(10000),scale)
    # Far right grandstand rises behind the running track.
    far_a,far_b=ground(1340,365),ground(2090,450);fv=far_b-far_a;fa=fv.normalized();back=Vector((-fa.y,fa.x,0));back=back if back.y>0 else -back
    for row in range(27):
        a=far_a+back*(row*.78)+Vector((0,0,row*.43));b=far_b+back*(row*.78)+Vector((0,0,row*.43))
        arch.poly([a,b,b+back*.77,a+back*.77],blue)
        for col in range(70):
            p=a+(b-a)*col/69+back*.25
            if col%17 not in (0,1):person(p.x,p.y,p.z+.06,2000+row*70+col,.93)
    # Track-side banners and protective rails.
    bannermats=[blue,M('banner green','#326955'),M('banner ochre','#b69e47'),cream]
    for i,(px,py) in enumerate([(174,410),(214,432),(253,451),(289,470),(333,497),(377,524),(430,568),(500,619),(577,681),(673,750),(783,837),(922,931),(1110,1050),(1530,1240)]):
        p=ground(px,py);height=8.0
        for dx in [-.46,.46]:arch.cylinder(p+Vector((dx,0,0)),p+Vector((dx,0,height)),.043,ink,6)
        arch.poly([p+Vector((-.43,0,height-.4)),p+Vector((.43,0,height-.4)),p+Vector((.43,0,height-5.9)),p+Vector((-.43,0,height-5.9))],bannermats[i%4])
    # Real podium, high-jump frame and tiny source characters at the event point.
    for px,py,sz in [(1166,540,(2.7,1.6,.7)),(1400,590,(3.5,.7,.35)),(950,676,(2.8,.6,.3)),(1450,490,(3,.5,.3))]:
        p=ground(px,py);arch.box(p+Vector((0,0,sz[2]/2)),sz,poleblue,blue,cream)
    a,b=ground(1165,640),ground(1235,653)
    for p in [a,b]:arch.cylinder(p,p+Vector((0,0,4.0)),.08,poleblue,8)
    arch.cylinder(a+Vector((0,0,4)),b+Vector((0,0,4)),.05,cream,8)
    center=ground(1410,521);ctx['impact_center']=center
    for i,(dx,dy) in enumerate([(-1.3,.1),(0,0),(1,.4)]):
        p=center+Vector((dx,dy,.05));coat=scarlet if i==0 else white;arch.ellipsoid(p+Vector((0,0,1.55)),(.18,.16,.20),[skin[0]]*3,10,5)
        arch.box(p+Vector((0,0,1.05)),(.44,.28,.70),coat)
        for side in [-1,1]:arch.cylinder(p+Vector((side*.12,0,.05)),p+Vector((side*.12,0,.73)),.11,navy,8)
    arch.finish();crowd.finish();land.finish();lines.finish()
    # Deforming circular crater. The topology stays fixed for blend-shape bake.
    verts=[];faces=[];rings=[0,2.0,4.2,6.2,8.1,9.3];segs=72
    for r in rings:
        for j in range(segs):verts.append(tuple(center+Vector((r*math.cos(j*math.tau/segs),r*math.sin(j*math.tau/segs),.065))))
    for k in range(len(rings)-1):
        for j in range(segs):faces.append((k*segs+j,k*segs+(j+1)%segs,(k+1)*segs+(j+1)%segs,(k+1)*segs+j))
    crater=H.mesh_object('C01 ground impact crater',verts,faces,grass,root);crater.data.materials.append(M('crater exposed earth','#73684d'))
    for p in crater.data.polygons:p.material_index=1 if p.index<segs*2 else 0
    ctx['deform_meshes'].append(crater)
    # Expanding translucent pressure ring, native mesh deformation.
    wave_mat=M('pressure wave','#f4f6d6');n=wave_mat.node_tree.nodes;l=wave_mat.node_tree.links;out=next(q for q in n if q.bl_idname=='ShaderNodeOutputMaterial');em=next(q for q in n if q.bl_idname=='ShaderNodeEmission')
    tr=n.new('ShaderNodeBsdfTransparent');mix=n.new('ShaderNodeMixShader');mix.inputs[0].default_value=.65;l.new(tr.outputs[0],mix.inputs[1]);l.new(em.outputs[0],mix.inputs[2]);l.new(mix.outputs[0],out.inputs[0]);ctx['animated_sockets'].append(mix.inputs[0])
    verts=[(0,0,0)]*(128*2);faces=[(i,(i+1)%128,(i+1)%128+128,i+128) for i in range(128)]
    wave=H.mesh_object('C01 expanding pressure ring',verts,faces,wave_mat,root);ctx['deform_meshes'].append(wave)
    # Volumetric cream/violet debris puffs and rim clods.
    dustmat=M('impact dust cream','#efeecb','#aaaac6');clods=[]
    for i in range(96):
        obj=H.sphere('C01 impact dust '+str(i),(0,0,0),(1,1,1),dustmat,root,0,8,5)
        data=(rng.uniform(0,math.tau),rng.uniform(.6,1.7),rng.random(),rng.uniform(.7,1.8))
        clods.append((obj,data));ctx['transform_objects'].append(obj)
    # Radial impact flash geometry stays in camera space and exists for two frames.
    flashroot=H.empty('C01 impact radial flash',ctx['camera']);flashwhite=H.material('C01 flash cream','#f5f1d4');flashdark=H.material('C01 flash navy','#211d35')
    fb=Batch('C01 flash radial wedges',coll,flashroot)
    def camera_p(px,py):return ((px-960)/1920*(36/50)*2,(540-py)/1920*(36/50)*2,-2)
    for i in range(64):
        angle=i*math.tau/64+rng.uniform(-.025,.025);start=rng.uniform(80,160);end=rng.uniform(650,1900);width=rng.uniform(2,20)
        cx,cy=1410,533;vx,vy=math.cos(angle),math.sin(angle)
        fb.poly([camera_p(cx+vx*start,cy+vy*start),camera_p(cx+vx*end-vy*width,cy+vy*end+vx*width),camera_p(cx+vx*end+vy*width,cy+vy*end-vx*width)],flashdark if i%4==0 else flashwhite)
    fb.finish()
    # Scoreboard glass crack and expelled shards, rising only at the final beat.
    crackroot=H.empty('C01 scoreboard cracked glass',boardroot);crackroot.scale=(1,1,1)
    crackmat=M('scoreboard crack white','#f8fbef');crackline=Lines('C01 scoreboard cracks',coll,crackroot)
    crackpaths=[[(-10.6,-.82,.4),(-9,-.82,.7),(-7,-.82,2.3),(-4.5,-.82,3.6),(-1.5,-.82,4.7),(1.2,-.82,4.9),(3.7,-.82,6.4),(6.5,-.82,8),(9,-.82,8.4),(10.7,-.82,10)],
                [(-7,-.83,2.3),(-4,-.83,2),(-1.8,-.83,.8)],[(1.2,-.83,4.9),(1.8,-.83,6.2),(4.6,-.83,7.2)]]
    for pp in crackpaths:crackline.add(pp,crackmat,.085)
    crackline.finish();shards=[]
    for i in range(24):
        t=rng.random();x=interp(-10,10,t);z=interp(.7,9.5,t)+rng.uniform(-.7,.7)
        obj=H.profile('C01 glass shard '+str(i),[(-.15,-.13),(.15,-.04),(.05,.34)],.06,crackmat,crackroot,0,.012);obj.location=(x,-1,z)
        shards.append((obj,Vector(obj.location),rng.uniform(-1,1)));ctx['transform_objects'].append(obj)
    ctx['impact']={'root':root,'crater':crater,'rings':rings,'segs':segs,'wave':wave,'wave_alpha':mix.inputs[0],'clods':clods,'flash':flashroot,'crack':crackroot,'shards':shards}
    ctx['impact_objects']=_descendants(root)+_descendants(flashroot)
    for o in ctx['impact_objects']:o.hide_render=True;o.hide_viewport=True


def _evaluate_impact(ctx,frame):
    d=ctx['impact'];camera=ctx['camera'];eye,target=ctx['impact_base_camera'];pull=ease((frame-536)/21)
    eye1=eye+Vector((-8,-24,13))*pull;target1=target+Vector((-12,0,0))*pull
    push=ease((frame-563)/12);board=ctx['scoreboard_center'];board_normal=ctx['scoreboard_root'].rotation_euler.to_matrix()@Vector((0,-1,0));eye2=board+board_normal*65+Vector((0,0,14));target2=board+Vector((0,0,-7.5))
    camera.location=eye1.lerp(eye2,push);target=target1.lerp(target2,push)
    shake=(1-ease((frame-540)/20))*max(0,math.sin((frame-539)*1.7)) if frame>=540 else 0
    camera.location+=Vector((.16*shake,0,.12*math.sin(frame*2.3)*shake))
    camera.rotation_euler=(target-camera.location).to_track_quat('-Z','Y').to_euler();camera.data.lens=50;camera.data.dof.use_dof=False;camera.data.clip_end=900
    for socket in ctx['impact_flash_sockets']:socket.default_value=1 if frame in (538,539) else 0
    H.set_visible(d['root'],True);H.set_visible(d['flash'],frame in (538,539));H.set_visible(d['crack'],frame>=578)
    H.set_visible(ctx['viewroot'],False)
    center=ctx['impact_center'];age=max(0,frame-538);grow=ease(age/4);settle=ease((age-4)/15)
    for k,r in enumerate(d['rings']):
        for j in range(d['segs']):
            angle=j*math.tau/d['segs'];rr=r*(.25+.75*grow);profile=[-.45,-1.0,.3,2.5,1.2,0][k]
            z=.065+grow*profile*(1-.72*settle)+.22*grow*math.sin(angle*9+k)
            d['crater'].data.vertices[k*d['segs']+j].co=center+Vector((rr*math.cos(angle),rr*math.sin(angle),z))
    d['crater'].data.update();H.set_visible(d['crater'],frame>=538)
    radius=sample([(536,0),(538,3.5),(540,27),(544,70),(550,120),(583,180)],frame)[0]
    for j in range(128):
        a=j*math.tau/128
        for k in range(2):
            rr=radius+(k-.5)*(.7+.015*radius);d['wave'].data.vertices[k*128+j].co=center+Vector((rr*math.cos(a),rr*math.sin(a),.16+.10*math.sin(a*12+frame)))
    d['wave'].data.update();H.set_visible(d['wave'],538<=frame<551);d['wave_alpha'].default_value=.65*(1-ease((frame-544)/7))
    wl,wr,wallh=ctx['impact_wall']
    for i,(obj,(angle,size,seed,velocity)) in enumerate(d['clods']):
        if i<52:
            t=max(0,frame-(540+i%5))/30;active=frame>=540+i%5
            rr=(2+seed*7)+t*(4+seed*9)
            obj.location=center+Vector((rr*math.cos(angle),rr*math.sin(angle),.6+size*.35+max(0,t*4-4*t*t)))
            scale=size*ease((frame-540-i%5)/4)*(1-.35*ease((frame-555)/24))
        else:
            t=max(0,frame-566)/30;active=frame>=566
            u=(i-52)/43;obj.location=wl.lerp(wr,u)+Vector((0,-1.5,1.0+math.sin(u*15)*.7))
            if i%5==0:obj.location.z=wallh+.3+t*2.5
            scale=size*ease((frame-566)/7)*(.9 if i%5 else .65)
        obj.scale=(scale*1.3,scale*.9,scale);obj.rotation_euler=(seed,velocity,angle);H.set_visible(obj,active)
    for i,(obj,base,velocity) in enumerate(d['shards']):
        t=max(0,frame-578)/30;obj.location=base+Vector((velocity*t*3,-t*5,t*(1+velocity)*2-t*t*5));obj.rotation_euler=(t*8,velocity*t*6,t*4)
    bpy.context.view_layer.update()
    return {'source_frame':frame,'coverage':'high stadium impact, pressure ring, debris and scoreboard push','impact_flash':frame in (538,539),'shockwave_radius_model_units':radius,'visual_approved':False}


# Final dispatcher for this continuation prototype. Close-up code and its R05
# handoff remain byte-for-byte archived; the new scenes use the same camera.


def build_scene():
    ctx=_build_cuff_base();_build_impact(ctx)
    ctx['range']=[308,584];ctx['coverage_status']='CLOSEUP_FROZEN_CONTINUATION_UNREVIEWED'
    ctx['extended_visibility_objects']+=ctx['impact_objects']+_descendants(ctx['viewroot'])
    evaluate(ctx,FIRST)
    return ctx


def evaluate(ctx,source_frame):
    if not ctx.get('extended'):return _evaluate_closeup(ctx,source_frame)
    if not 308<=source_frame<584:raise ValueError('C01 cuff implements [308,584); other shots are outside this module')
    close=source_frame<387;wide=387<=source_frame<536;impact=source_frame>=536
    for o in ctx['close_background']:o.hide_render=not close;o.hide_viewport=not close
    for o in ctx['wide_objects']:o.hide_render=not wide;o.hide_viewport=not wide
    for o in ctx.get('impact_objects',[]):o.hide_render=not impact;o.hide_viewport=not impact
    H.set_visible(ctx['mainhand']['root'],not impact);H.set_visible(ctx['cuffroot'],not impact)
    if close:
        for name,(loc,rot,scale) in ctx['close_base_transform'].items():
            obj=bpy.data.objects[name];obj.location=loc;obj.rotation_euler=rot;obj.scale=scale
        for tube,radii,thickness in ctx['close_tube_config']:tube['radii']=radii;tube['thickness']=thickness
        ctx['front'].scale=(1,1,1);ctx['rear'].scale=(1,1,1);ctx['viewroot'].location=(0,0,0)
        ctx['camera'].data.lens=64;ctx['camera'].data.dof.use_dof=True;ctx['camera'].data.dof.aperture_fstop=.45;ctx['camera'].data.clip_end=200
        H.set_visible(ctx['wide_lever'],False)
        return _evaluate_closeup(ctx,source_frame)
    if wide:return _evaluate_wide(ctx,source_frame)
    return _evaluate_impact(ctx,source_frame)


def bake(ctx,blender_frame):
    return _bake_all(ctx,blender_frame)
