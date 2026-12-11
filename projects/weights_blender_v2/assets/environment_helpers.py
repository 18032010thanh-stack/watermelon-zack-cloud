"""Hand-authored Blender geometry helpers. No external or generated imagery."""
from __future__ import annotations
import math
import bpy
from mathutils import Vector

_mats = {}


def linear(v):
    return v/12.92 if v <= .04045 else ((v+.055)/1.055)**2.4


def rgb(hex_color):
    s = hex_color.lstrip('#')
    return tuple(linear(int(s[i:i+2],16)/255) for i in (0,2,4))


def material(name, color, surface='paint', roughness=.7):
    key=(name,color,surface,roughness)
    try:
        if key in _mats and _mats[key].name in bpy.data.materials:
            return _mats[key]
    except ReferenceError:
        _mats.pop(key,None)
    mat=bpy.data.materials.new('ENV.'+name)
    col=(*rgb(color),1)
    mat.diffuse_color=col
    mat.use_nodes=True
    n=mat.node_tree.nodes;n.clear();l=mat.node_tree.links
    out=n.new('ShaderNodeOutputMaterial')
    if surface=='water':
        s=n.new('ShaderNodeBsdfPrincipled')
        s.inputs['Base Color'].default_value=col
        s.inputs['Metallic'].default_value=.90
        s.inputs['Roughness'].default_value=roughness
        s.inputs['IOR'].default_value=1.333
        if 'Emission Color' in s.inputs:
            s.inputs['Emission Color'].default_value=col
            s.inputs['Emission Strength'].default_value=.08
    else:
        s=n.new('ShaderNodeEmission');s.inputs['Color'].default_value=col
        s.inputs['Strength'].default_value=1
    l.new(s.outputs[0],out.inputs['Surface'])
    _mats[key]=mat
    return mat


def collection(name):
    c=bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(c)
    return c


def empty(name,coll,parent=None):
    o=bpy.data.objects.new(name,None);coll.objects.link(o);o.parent=parent
    return o


class Batch:
    """Combines hand-built primitives into a few meshes without operator overhead."""
    def __init__(self,name,coll,parent=None):
        self.name=name;self.coll=coll;self.parent=parent
        self.vertices=[];self.faces=[];self.materials=[];self.indices=[];self.mat_map={}
        self.smooth_faces=set()

    def mat(self,m):
        if m.name not in self.mat_map:
            self.mat_map[m.name]=len(self.materials);self.materials.append(m)
        return self.mat_map[m.name]

    def poly(self,points,mat):
        start=len(self.vertices);self.vertices.extend(tuple(p) for p in points)
        self.faces.append(tuple(range(start,start+len(points))));self.indices.append(self.mat(mat))

    def box(self,center,size,mat,side=None,top=None):
        x,y,z=center;a,b,c=(q/2 for q in size)
        v=[(x-a,y-b,z-c),(x+a,y-b,z-c),(x+a,y+b,z-c),(x-a,y+b,z-c),
           (x-a,y-b,z+c),(x+a,y-b,z+c),(x+a,y+b,z+c),(x-a,y+b,z+c)]
        for ids,m in [((0,3,2,1),side or mat),((0,1,5,4),mat),
                      ((1,2,6,5),side or mat),((2,3,7,6),side or mat),
                      ((3,0,4,7),side or mat),((4,5,6,7),top or mat)]:
            self.poly([v[i] for i in ids],m)

    def cylinder(self,start,end,radius,mat,sides=12,shade=None):
        a,b=Vector(start),Vector(end);direction=(b-a).normalized()
        helper=Vector((0,0,1)) if abs(direction.z)<.94 else Vector((0,1,0))
        u=direction.cross(helper).normalized();v=direction.cross(u).normalized()
        rings=[]
        for center in (a,b):
            rings.append([center+radius*(math.cos(j*math.tau/sides)*u+math.sin(j*math.tau/sides)*v) for j in range(sides)])
        self.poly(list(reversed(rings[0])),shade or mat);self.poly(rings[1],mat)
        for j in range(sides):
            k=(j+1)%sides
            m=shade if shade and (j% sides)>=sides//2 else mat
            self.poly([rings[0][j],rings[0][k],rings[1][k],rings[1][j]],m)

    def ellipsoid(self,center,radii,mats,segments=12,rings=6):
        cx,cy,cz=center;rx,ry,rz=radii
        start=len(self.vertices)
        for k in range(rings+1):
            p=-math.pi/2+math.pi*k/rings
            for j in range(segments):
                t=j*math.tau/segments
                self.vertices.append((cx+rx*math.cos(p)*math.cos(t),cy+ry*math.cos(p)*math.sin(t),cz+rz*math.sin(p)))
        for k in range(rings):
            for j in range(segments):
                jj=(j+1)%segments
                # Deliberate two/three-tone painted facets, rather than a PBR skin.
                idx=0 if k<rings//3 else 1 if j<segments//2 else min(2,len(mats)-1)
                self.smooth_faces.add(len(self.faces))
                self.faces.append((start+k*segments+j,start+k*segments+jj,start+(k+1)*segments+jj,start+(k+1)*segments+j))
                self.indices.append(self.mat(mats[min(idx,len(mats)-1)]))

    def finish(self):
        mesh=bpy.data.meshes.new(self.name+'.Geometry');mesh.from_pydata(self.vertices,[],self.faces);mesh.update()
        obj=bpy.data.objects.new(self.name,mesh);self.coll.objects.link(obj);obj.parent=self.parent
        for mat in self.materials:mesh.materials.append(mat)
        for face,idx in zip(mesh.polygons,self.indices):
            face.material_index=idx
            face.use_smooth=face.index in self.smooth_faces
        return obj


class Lines:
    def __init__(self,name,coll,parent=None):
        self.name=name;self.coll=coll;self.parent=parent;self.groups={}

    def add(self,points,mat,width=.015,closed=False):
        key=(mat.name,width)
        self.groups.setdefault(key,(mat,[]))[1].append((list(points),closed))

    def finish(self):
        objects=[]
        for i,((_,width),(mat,paths)) in enumerate(self.groups.items()):
            curve=bpy.data.curves.new(self.name+f'.{i:02d}','CURVE');curve.dimensions='3D';curve.resolution_u=1
            curve.bevel_depth=width;curve.bevel_resolution=0;curve.resolution_u=1
            for pts,closed in paths:
                s=curve.splines.new('POLY');s.points.add(len(pts)-1)
                for p,co in zip(s.points,pts):p.co=(*co,1)
                s.use_cyclic_u=closed
            obj=bpy.data.objects.new(curve.name,curve);self.coll.objects.link(obj);obj.parent=self.parent
            curve.materials.append(mat);objects.append(obj)
        return objects


def text(name,body,location,size,mat,coll,parent=None,rotation=(math.pi/2,0,0),align='CENTER'):
    data=bpy.data.curves.new(name,'FONT');data.body=body;data.size=size;data.align_x=align
    data.align_y='CENTER';data.extrude=0;data.resolution_u=3
    obj=bpy.data.objects.new(name,data);coll.objects.link(obj);obj.parent=parent
    obj.location=location;obj.rotation_euler=rotation;data.materials.append(mat)
    return obj


def look_at(obj,target):
    obj.rotation_euler=(Vector(target)-obj.location).to_track_quat('-Z','Y').to_euler()


def camera(name,location,target,lens=35,coll=None):
    data=bpy.data.cameras.new(name);data.lens=lens;data.sensor_width=36;data.clip_end=800
    obj=bpy.data.objects.new(name,data);(coll or bpy.context.scene.collection).objects.link(obj)
    obj.location=location;look_at(obj,target);return obj
