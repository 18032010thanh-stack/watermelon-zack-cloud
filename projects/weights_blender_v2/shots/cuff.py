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
        palm=H.mesh_object(name+' palm',verts,faces,skin,distal);palm.location=(0,-.01,-.61)
        for face in palm.data.polygons:face.use_smooth=True
        subdiv=palm.modifiers.new('Rounded metacarpal surface','SUBSURF');subdiv.levels=1;subdiv.render_levels=1
        bpy.context.view_layer.objects.active=palm;bpy.ops.object.modifier_apply(modifier=subdiv.name)
        H.shell(palm,.010)
    else:
        palm=H.sphere(name+' palm',(0,-.01,-.61),(.59,.29,.61),skin,distal,.012,40,24)
    wrist=H.tube(name+' wrist',root,skin,(.62,.51,.49),.005)
    H.update_tube(wrist,(0,0,.22),(0,0,-.12),(0,0,-.51))
    fingers=[];nails=[]
    nailmat=H.material('Nail soft lavender','#d5cee2')
    for i,(x,length,radius) in enumerate([(-.39,.94,.15),(-.13,1.07,.166),(.15,.99,.16),(.38,.78,.135)]):
        tube=H.tube(name+' finger '+str(i),distal,skin,(radius,radius*.93,radius*.79),.010)
        nail=H.sphere(name+' nail '+str(i),(0,0,0),(radius*.58,.008,.11),nailmat,distal,.001,20,12)
        fingers.append({'tube':tube,'base':Vector((x,-.005,-.88)),'length':length,'radius':radius})
        nails.append(nail)
    thumb=H.tube(name+' thumb',distal,skin,(.22,.185,.145),.010)
    t_nail=H.sphere(name+' thumb nail',(0,0,0),(.10,.008,.13),nailmat,distal,.001,20,12)
    return {'root':root,'distal':distal,'palm':palm,'forearm':forearm,'wrist':wrist,'fingers':fingers,'nails':nails,'thumb':thumb,'thumb_nail':t_nail}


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


def pose_hand(rig,closed,spread=0.,targets=None,curl_sign=-1,middles=None,pips=None,thumb_target=None,target_weight=1.):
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
    b=Vector((-.73+closed*.08,-.12-closed*.24,-.69))
    c=Vector((-.69+closed*.36,-.16-closed*.38,-.98+closed*.04))
    if thumb_target is not None:
        b=b.lerp(Vector(thumb_target[0]),target_weight);c=c.lerp(Vector(thumb_target[1]),target_weight)
    rounded_finger(rig['thumb'],a,b,c)
    rig['thumb_nail'].location=c+Vector((0,-.12,.025))


def background():
    # Physical grass/track geometry with procedural texture and photographic DOF.
    groundmat=bpy.data.materials.new('Cuff ground / procedural grass');groundmat.use_nodes=True
    n=groundmat.node_tree.nodes;l=groundmat.node_tree.links;n.clear()
    out=n.new('ShaderNodeOutputMaterial');em=n.new('ShaderNodeEmission');noise=n.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value=2.4;noise.inputs['Detail'].default_value=3.
    geom=n.new('ShaderNodeNewGeometry');l.new(geom.outputs['Position'],noise.inputs['Vector'])
    ramp=n.new('ShaderNodeValToRGB');ramp.color_ramp.elements[0].color=H.rgba('#4f8d2f');ramp.color_ramp.elements[1].color=H.rgba('#9bbe51')
    l.new(noise.outputs['Fac'],ramp.inputs[0]);l.new(ramp.outputs[0],em.inputs['Color']);l.new(em.outputs[0],out.inputs['Surface'])
    H.box('Grass field',(0,7,-1.9),(45,50,.12),groundmat,None,0,0)
    red=H.material('Track in cuff closeup','#8f3830')
    white=H.material('Track pale boundary','#f1e5b8')
    H.mesh_object('Red running track',[(10,-18,-1.83),(40,-18,-1.83),(40,30,-1.83),(-7.6,30,-1.83)],[(0,1,2,3)],red)
    H.mesh_object('Pale track border',[(9.80,-18,-1.82),(10.02,-18,-1.82),(-7.58,30,-1.82),(-7.80,30,-1.82)],[(0,1,2,3)],white)
    cream=H.material('Stadium cream concrete','#c4c2b5')
    equipment_face=H.material('Stadium cream equipment','#eadbb9')
    blue=H.material('Stadium equipment blue','#214a84')
    H.box('Far stadium wall',(0,14,-1.1),(35,.45,1.4),cream,None,.05,0)
    for j in range(5):H.box('Bleacher tier '+str(j),(0,15+j*.65,-.2+j*.43),(36,.75,.40),cream,None,.02,0)
    rng=random.Random(1000387);palette=['#627997','#b87d64','#c4b37a','#5c8b77','#8283ac','#c7c8b7']
    people_mats=[H.material('Distant stadium crowd '+str(i),c) for i,c in enumerate(palette)]
    for i in range(190):
        row=i%5;x=-16+(i//5)*.85+rng.uniform(-.12,.12);y=15+row*.65;z=.12+row*.43
        H.sphere('Distant crowd head '+str(i),(x,y,z),(.13,.11,.16),people_mats[i%len(people_mats)],None,0,8,6)
        H.sphere('Distant crowd torso '+str(i),(x,y+.025,z-.27),(.21,.13,.22),people_mats[(i+2)%len(people_mats)],None,0,8,6)
    for i,(x,y) in enumerate([(4.2,8),(7,10),(10,11)]):
        H.box('Blue podium '+str(i),(x,y,-1.45),(2.3,1.4,.75),blue,None,.03,0)
        H.box('Cream podium face '+str(i),(x,y-.71,-1.45),(1.9,.025,.49),equipment_face,None,0,0)


def build_scene():
    scene=bpy.context.scene
    background()
    viewroot=H.empty('C01 camera-plane construction root')
    cuffroot=H.empty('Wrist cuff root',viewroot)
    wristroot=H.empty('Wrist and hand root',viewroot)
    skin=H.material('C01 skin','#b9b4d5','#8e84ad')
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
    inside=H.material('C01 polished inner steel','#b1c2cf','#67879f')
    letters=H.material('C01 raised 1000 LB','#969eb1','#5c607a')
    ink=H.material('C01 dark ink','#211d2c')
    front=H.empty('Front shell hinged group',cuffroot,(1.03,0,0))
    rear=H.empty('Rear shell hinged group',cuffroot,(1.03,0,0))
    ring_half('Front numbered half',front,math.pi,math.tau,metal,inside)
    ring_half('Back half',rear,0,math.pi,metal,inside)
    label(front,letters)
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
         'front':front,'rear':rear,'latchroot':latchroot,'skin':skin,'metal':metal,'letters':letters,'dust':dust,'glint':glintroot,
         'range':[FIRST,END],'contact_metrics':{},'coverage_status':'CLOSEUP_ONLY_UNREVIEWED'}
    ctx['pose_cache']={}
    deform=[]
    for rig in (mainhand,helper):
        for tube in [rig['forearm'],rig['wrist'],rig['thumb']]+[f['tube'] for f in rig['fingers']]:
            deform.extend(o for o in (tube['object'],tube['ink']) if o)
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


def evaluate(ctx,source_frame):
    if not FIRST <= source_frame < END:
        raise ValueError('C01 cuff close-up implements source [308,387); other cuts require separate scenes')
    f=source_frame
    distance,pitch=sample([(308,9.25,35),(324,9.7,35),(350,10.3,32),(368,10.6,28),(378,12.0,20),(386,12.8,10)],f)
    pitch=math.radians(pitch)
    ctx['camera'].location=(0,-distance*math.cos(pitch),distance*math.sin(pitch))
    ctx['camera'].rotation_euler=(-ctx['camera'].location).to_track_quat('-Z','Y').to_euler()
    ctx['viewroot'].rotation_euler=(-pitch,0,0)
    detach=ease((f-378)/8)
    opening=ease((f-369)/9)
    angle=math.radians(sample([(308,-44),(350,-42),(370,-43),(378,-61),(386,-25)],f)[0])
    ctx['cuffroot'].location=(interp(.30,.42,detach),0,interp(.25,-.06,detach))
    ctx['cuffroot'].scale=tuple(interp(a,.82,detach) for a in (1.03,1.03,1.10))
    ctx['cuffroot'].rotation_euler=(interp(-math.radians(21)*opening,math.radians(-45),detach),interp(angle,math.radians(45),detach),0)
    ctx['wristroot'].location=(interp(.34,-1.30,detach),interp(0,-.04,detach),interp(.17,1.40,detach))
    ctx['wristroot'].rotation_euler=(-math.radians(21)*opening,interp(angle,math.radians(-70),detach),0)
    ctx['front'].rotation_euler=(0,0,0)
    ctx['rear'].rotation_euler=(0,0,math.radians(sample([(308,0),(373,0),(378,-28),(382,-56),(386,-70)],f)[0]))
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
    finger_closed=interp(finger_closed,.68,detach)
    ctx['mainhand']['root'].location.z=interp(-.89,-.42,opening)
    ctx['mainhand']['distal'].rotation_euler=(0,math.radians(interp(34,25,detach))*opening,0)
    ctx['mainhand']['palm'].scale=(interp(1,.95,opening),1,1)
    ctx['mainhand']['forearm']['radii']=tuple(interp(a,b,opening) for a,b in zip((.63,.74,.83),(.44,.66,.83)))
    H.update_tube(ctx['mainhand']['forearm'],(0,0,.10),(.01,.04,1.7),(-.12,.12,3.9))
    ctx['mainhand']['wrist']['radii']=tuple(interp(a,b,opening) for a,b in zip((.62,.51,.49),(.42,.40,.38)))
    wrist_end=ctx['mainhand']['distal'].rotation_euler.to_matrix()@Vector((0,0,-.50))
    H.update_tube(ctx['mainhand']['wrist'],(0,0,.22),(0,0,-.10),wrist_end)
    pose_hand(ctx['mainhand'],finger_closed,spread=.35*ease((f-372)/6),curl_sign=1)
    for nail in ctx['mainhand']['nails']:H.set_visible(nail,f>=375)
    # Helper hand is independently attached to the latch while touching it.
    release=ease((f-363)/8)
    helper=ctx['helper'];helper['root'].location=(-1.46-1.65*release,-.70,-1.29-.20*release)
    helper['root'].rotation_euler=(0,math.radians(-114)-math.radians(12)*release,math.radians(-8))
    H.set_visible(helper['root'],f<=374)
    bpy.context.view_layer.update()
    targets=None;middles=None;pips=None;thumb_target=None
    if f<371:
        targets=[];middles=[];pips=[]
        inv=helper['distal'].matrix_world.inverted()
        view_inv=ctx['viewroot'].matrix_world.inverted()
        for i in range(4):
            # Four pads clasp around the tab; thumb opposes from below.
            world=ctx['latchroot'].matrix_world@Vector((-.20,-.23,(i-1.5)*.27))
            targets.append(tuple(inv@world))
            in_view=view_inv@world
            knuckle=ctx['viewroot'].matrix_world@(in_view+Vector((-.40-.02*i,-.08-.08*i,.12+.04*i)))
            middles.append(tuple(inv@knuckle))
            joint=ctx['viewroot'].matrix_world@(in_view+Vector((-.21,-.22-.04*i,.02)))
            pips.append(tuple(inv@joint))
        thumb_world=ctx['latchroot'].matrix_world@Vector((-.20,-.29,-.42))
        thumb_view=view_inv@thumb_world
        thumb_target=(tuple(inv@(ctx['viewroot'].matrix_world@(thumb_view+Vector((-.27,-.14,-.22))))),tuple(inv@thumb_world))
        ctx['contact_metrics']={'helper_fingertips_mode':'latch_parented_targets','contact_frames':[308,364]}
    else:ctx['contact_metrics']={'helper_fingertips_mode':'released','release_start_frame':364}
    pose_hand(helper,.85*(1-release),spread=release,targets=targets,middles=middles,pips=pips,thumb_target=thumb_target,target_weight=1-release)
    # During the final transfer, contact targets lie on the real outer free rim.
    # The grip is blended in while the wrist clears; tips never teleport to it.
    grip=ease((f-380)/6)
    if grip:
        bpy.context.view_layer.update()
        inv=ctx['mainhand']['distal'].matrix_world.inverted()
        grip_targets=[];grip_middles=[];grip_pips=[]
        view_inv=ctx['viewroot'].matrix_world.inverted()
        for i in range(4):
            world=ctx['front'].matrix_world@Vector((-1.83,-.65,-.48+i*.28))
            grip_targets.append(tuple(inv@world))
            local=view_inv@world
            grip_middles.append(tuple(inv@(ctx['viewroot'].matrix_world@(local+Vector((-.02,-.20,.24))))))
            grip_pips.append(tuple(inv@(ctx['viewroot'].matrix_world@(local+Vector((.005,-.22,.075))))))
        thumb_world=ctx['front'].matrix_world@Vector((-1.73,-.224,-.725))
        thumb_end=inv@thumb_world
        pose_hand(ctx['mainhand'],finger_closed,targets=grip_targets,middles=grip_middles,pips=grip_pips,curl_sign=1,target_weight=grip,
                  thumb_target=(tuple(thumb_end+Vector((-.15,-.10,.18))),tuple(thumb_end)))
        ctx['contact_metrics']['wearing_hand_grip']='blended real cuff rim targets'
        ctx['contact_metrics']['wearing_hand_grip_weight']=grip
    # Source brightens from cool lavender into sunlit white across 10.8–11.4s.
    sun=ease((f-324)/18)
    mixcol=lambda a,b:tuple(interp(x,y,sun) for x,y in zip(H.rgba(a),H.rgba(b)))
    set_ramp_colors(ctx['skin'],mixcol('#b9b4d5','#fffdfb'),mixcol('#8e84ad','#aaa1c3'))
    set_ramp_colors(ctx['metal'],mixcol('#525b70','#626562'),mixcol('#343649','#3e4247'))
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
