"""Hand-authored Blender geometry helpers. No generated images or image planes."""
from __future__ import annotations
import math
import bpy
from mathutils import Vector

INK = '#191825'
_MATS = {}

def srgb(x):
    return x/12.92 if x <= .04045 else ((x+.055)/1.055)**2.4

def rgba(hexcolor):
    h=hexcolor.lstrip('#')
    return tuple(srgb(int(h[i:i+2],16)/255) for i in (0,2,4))+(1,)

def material(name, color, shade=None):
    """Cycles-compatible stepped normal lighting, without Shader To RGB."""
    key=(name,color,shade)
    if key in _MATS and _MATS[key].name in bpy.data.materials:
        return _MATS[key]
    mat=bpy.data.materials.new(name);mat.use_nodes=True;mat.diffuse_color=rgba(color)
    nodes=mat.node_tree.nodes;nodes.clear();links=mat.node_tree.links
    out=nodes.new('ShaderNodeOutputMaterial');em=nodes.new('ShaderNodeEmission')
    em.inputs['Color'].default_value=rgba(color);em.inputs['Strength'].default_value=1
    if shade:
        geom=nodes.new('ShaderNodeNewGeometry')
        dot=nodes.new('ShaderNodeVectorMath');dot.operation='DOT_PRODUCT'
        dot.inputs[1].default_value=Vector((-.55,-.8,1.0)).normalized()
        links.new(geom.outputs['Normal'],dot.inputs[0])
        ramp=nodes.new('ShaderNodeValToRGB');ramp.color_ramp.interpolation='CONSTANT'
        ramp.color_ramp.elements[0].position=0;ramp.color_ramp.elements[0].color=rgba(shade)
        white_threshold=.10 if ('porcelain' in name.lower() or 'warm skin' in name.lower()) else .30
        ramp.color_ramp.elements[1].position=white_threshold;ramp.color_ramp.elements[1].color=rgba(color)
        links.new(dot.outputs['Value'],ramp.inputs[0]);links.new(ramp.outputs[0],em.inputs['Color'])
    links.new(em.outputs[0],out.inputs['Surface']);_MATS[key]=mat
    return mat

def outline_material():
    key=('ink_shell',)
    if key in _MATS and _MATS[key].name in bpy.data.materials:return _MATS[key]
    mat=bpy.data.materials.new('Ink shell / transparent front faces');mat.use_nodes=True
    n=mat.node_tree.nodes;n.clear();l=mat.node_tree.links
    out=n.new('ShaderNodeOutputMaterial');g=n.new('ShaderNodeNewGeometry')
    transparent=n.new('ShaderNodeBsdfTransparent');em=n.new('ShaderNodeEmission')
    em.inputs['Color'].default_value=rgba(INK)
    mix=n.new('ShaderNodeMixShader');l.new(g.outputs['Backfacing'],mix.inputs[0])
    l.new(transparent.outputs[0],mix.inputs[1]);l.new(em.outputs[0],mix.inputs[2])
    l.new(mix.outputs[0],out.inputs['Surface']);_MATS[key]=mat
    return mat

def empty(name,parent=None,location=(0,0,0)):
    o=bpy.data.objects.new(name,None);bpy.context.collection.objects.link(o)
    o.parent=parent;o.location=location;return o

def mesh_object(name,verts,faces,mat,parent=None):
    mesh=bpy.data.meshes.new(name+' mesh');mesh.from_pydata(verts,[],faces);mesh.update()
    o=bpy.data.objects.new(name,mesh);bpy.context.collection.objects.link(o);o.parent=parent
    if mat:mesh.materials.append(mat)
    return o

def shell(obj,thickness=.006):
    """Back-facing ink shell; valid in Cycles CPU. No Freestyle dependency."""
    sh=bpy.data.objects.new(obj.name+' ink',obj.data.copy());bpy.context.collection.objects.link(sh)
    sh.parent=obj;sh.data.materials.clear();sh.data.materials.append(outline_material())
    for v in sh.data.vertices:
        # Object has applied geometry scale. Each vertex expands along local normal.
        v.co+=v.normal*thickness
    sh.data.update()
    if hasattr(sh,'visible_shadow'):sh.visible_shadow=False
    return sh

def sphere(name,loc,scale,mat,parent=None,outline=.005,segments=32,rings=20):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segments,ring_count=rings,location=(0,0,0))
    o=bpy.context.object;o.name=name;o.parent=parent
    for v in o.data.vertices:
        v.co.x*=scale[0];v.co.y*=scale[1];v.co.z*=scale[2]
    o.data.update();o.location=loc
    for p in o.data.polygons:p.use_smooth=True
    o.data.materials.append(mat)
    if outline:shell(o,outline)
    return o

def box(name,loc,scale,mat,parent=None,bevel=.015,outline=.004):
    bpy.ops.mesh.primitive_cube_add(size=2,location=(0,0,0))
    o=bpy.context.object;o.name=name;o.parent=parent
    for v in o.data.vertices:
        v.co.x*=scale[0]/2;v.co.y*=scale[1]/2;v.co.z*=scale[2]/2
    o.data.update();o.location=loc;o.data.materials.append(mat)
    if bevel:
        mod=o.modifiers.new('Rounded authored edges','BEVEL');mod.width=bevel;mod.segments=3
        bpy.context.view_layer.objects.active=o;bpy.ops.object.modifier_apply(modifier=mod.name)
    if outline:shell(o,outline)
    return o

def stroke(name,points,mat,parent=None,width=.004,cyclic=False):
    c=bpy.data.curves.new(name,'CURVE');c.dimensions='3D';c.resolution_u=12
    c.bevel_depth=width;c.bevel_resolution=3;c.resolution_u=12
    sp=c.splines.new('BEZIER');sp.bezier_points.add(len(points)-1)
    for bp,co in zip(sp.bezier_points,points):
        bp.co=co;bp.handle_left_type='AUTO';bp.handle_right_type='AUTO'
    sp.use_cyclic_u=cyclic
    o=bpy.data.objects.new(name,c);bpy.context.collection.objects.link(o);o.parent=parent;c.materials.append(mat)
    return o

def patch(name,points,mat,parent=None,outline=0):
    o=mesh_object(name,points,[tuple(range(len(points)))],mat,parent)
    if outline:stroke(name+' outline',points,material('ink',INK),parent,outline,True)
    return o

def ellipse(name,x,y,z,rx,rz,mat,parent=None,outline=0):
    return patch(name,[(x+rx*math.cos(i*math.tau/48),y,z+rz*math.sin(i*math.tau/48)) for i in range(48)],mat,parent,outline)

def profile(name,points_xz,depth,mat,parent=None,bevel=.008,outline=.005):
    n=len(points_xz)
    verts=[(x,-depth/2,z) for x,z in points_xz]+[(x,depth/2,z) for x,z in points_xz]
    faces=[tuple(reversed(range(n))),tuple(range(n,n*2))]
    faces.extend((i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n))
    o=mesh_object(name,verts,faces,mat,parent)
    if bevel:
        mod=o.modifiers.new('Soft garment edge','BEVEL');mod.width=bevel;mod.segments=3
        bpy.context.view_layer.objects.active=o;bpy.ops.object.modifier_apply(modifier=mod.name)
    if outline:shell(o,outline)
    return o

def tube(name,parent,mat,radii=(.06,.055,.04),outline=.005,count=17,around=16):
    """Continuous deforming tube through shoulder/elbow/wrist or hip/knee/ankle."""
    # 17 rings; corners are smoothed by Hermite interpolation instead of rigid pieces.
    faces=[]
    for j in range(count-1):
        for i in range(around):
            faces.append((j*around+i,j*around+(i+1)%around,(j+1)*around+(i+1)%around,(j+1)*around+i))
    faces+=[tuple(reversed(range(around))),tuple((count-1)*around+i for i in range(around))]
    base=mesh_object(name,[(0,0,0)]*(count*around),faces,mat,parent)
    ink=mesh_object(name+' ink',[(0,0,0)]*(count*around),faces,outline_material(),parent) if outline else None
    for obj in (base,ink):
        if obj:
            for p in obj.data.polygons:p.use_smooth=True
    return {'object':base,'ink':ink,'radii':radii,'thickness':outline,'count':count,'around':around}

def hermite(p0,p1,m0,m1,t):
    return (2*t**3-3*t*t+1)*p0+(t**3-2*t*t+t)*m0+(-2*t**3+3*t*t)*p1+(t**3-t*t)*m1

def update_tube(tube,a,b,c):
    a,b,c=map(Vector,(a,b,c));centers=[]
    start=a+(a-b).normalized()*tube.get('start_extension',0.)
    for j in range(tube['count']):
        u=j/(tube['count']-1)
        if u<=.5:pt=hermite(start,b,b-start,(c-start)*.48,u*2)
        else:pt=hermite(b,c,(c-start)*.48,c-b,(u-.5)*2)
        centers.append(pt)
    for j,center in enumerate(centers):
        tangent=(centers[min(j+1,len(centers)-1)]-centers[max(0,j-1)]).normalized()
        ref=Vector((0,-1,0))
        if abs(tangent.dot(ref))>.92:ref=Vector((1,0,0))
        axis1=tangent.cross(ref).normalized();axis2=tangent.cross(axis1).normalized()
        u=j/(len(centers)-1);rr=tube['radii']
        radius=(rr[0]*(1-u*2)+rr[1]*u*2) if u<=.5 else rr[1]*(2-u*2)+rr[2]*(u*2-1)
        if tube.get('radius_profile'):
            profile=tube['radius_profile'];radius=profile[-1][1]
            for (ua,ra),(ub,rb) in zip(profile,profile[1:]):
                if ua<=u<=ub:
                    f=(u-ua)/(ub-ua);f=f*f*(3-2*f);radius=ra+(rb-ra)*f;break
        for i in range(tube['around']):
            angle=math.tau*i/tube['around'];direction=math.cos(angle)*axis1+math.sin(angle)*axis2
            k=j*tube['around']+i;tube['object'].data.vertices[k].co=center+direction*radius
            if tube['ink']:tube['ink'].data.vertices[k].co=center+direction*(radius+tube['thickness'])
    tube['object'].data.update()
    if tube['ink']:tube['ink'].data.update()
    for entry in tube.get('surface_lines',[]):
        points=[];normals=[]
        for u,angle in entry['path']:
            row=max(0.,min(tube['count']-1.,u*(tube['count']-1)));a=min(tube['count']-2,int(row));t=row-a
            ring=(angle%math.tau)/math.tau*tube['around'];i=int(ring);v=ring-i
            def at(j):return tube['object'].data.vertices[j*tube['around']+i%tube['around']].co.lerp(tube['object'].data.vertices[j*tube['around']+(i+1)%tube['around']].co,v)
            p=at(a).lerp(at(a+1),t);center=centers[a].lerp(centers[a+1],t);normal=(p-center).normalized()
            points.append(p+normal*entry.get('offset',.002));normals.append(normal)
        ob=entry['object']
        for j,p in enumerate(points):
            tangent=(points[min(j+1,len(points)-1)]-points[max(0,j-1)]).normalized();cross=tangent.cross(normals[j]).normalized()*entry['width']
            ob.data.vertices[j*2].co=p-cross;ob.data.vertices[j*2+1].co=p+cross
        ob.data.update()

def two_bone(a,c,length1,length2,pole):
    a,c,pole=Vector(a),Vector(c),Vector(pole);delta=c-a;distance=delta.length
    direction=delta.normalized() if distance>1e-7 else Vector((0,0,-1))
    distance=max(abs(length1-length2)+1e-5,min(length1+length2-1e-5,distance))
    along=(length1*length1-length2*length2+distance*distance)/(2*distance)
    height=math.sqrt(max(0,length1*length1-along*along))
    bend=pole-a;orth=bend-direction*bend.dot(direction)
    if orth.length<1e-6:orth=Vector((0,-1,0))
    return a+direction*along+orth.normalized()*height

def orient_z(obj,direction):
    obj.rotation_mode='QUATERNION';obj.rotation_quaternion=Vector(direction).to_track_quat('Z','Y')

def set_visible(obj,visible):
    # Avoid invalidating a large dependency graph for an unchanged flag.
    hidden=not visible
    if obj.hide_render!=hidden:obj.hide_render=hidden
    if obj.hide_viewport!=hidden:obj.hide_viewport=hidden
    for c in obj.children:set_visible(c,visible)
