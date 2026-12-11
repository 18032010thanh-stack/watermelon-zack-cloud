"""Blender adapter for the independent planar, analytic stick figure rig.

The authored rig is explicit world joint coordinates. No imported author rig,
armature, retargeted action or physical simulation is claimed. Thin flat meshes
give rounded strokes without sphere-joint bulges or cylindrical highlights.
"""
import math
import bpy
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt


def _linear(v):
    return v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4

def material(hex_color,opacity=1.):
    value=hex_color.lstrip('#').upper()
    opacity=round(max(0.,min(1.,opacity)),3)
    name='FIRE_stroke_'+value+(f'_alpha_{opacity:.3f}' if opacity<1 else '')
    mat=bpy.data.materials.get(name)
    if mat:return mat
    mat=bpy.data.materials.new(name);mat.use_nodes=True
    rgb=tuple(_linear(int(value[k:k+2],16)/255.) for k in (0,2,4))
    mat.diffuse_color=(*rgb,1)
    nodes=mat.node_tree.nodes;nodes.clear()
    output=nodes.new('ShaderNodeOutputMaterial')
    emit=nodes.new('ShaderNodeEmission')
    emit.inputs['Color'].default_value=(*rgb,1)
    emit.inputs['Strength'].default_value=1.
    if opacity<1:
        transparent=nodes.new('ShaderNodeBsdfTransparent')
        mix=nodes.new('ShaderNodeMixShader');mix.inputs[0].default_value=opacity
        mat.node_tree.links.new(transparent.outputs[0],mix.inputs[1])
        mat.node_tree.links.new(emit.outputs[0],mix.inputs[2])
        mat.node_tree.links.new(mix.outputs[0],output.inputs['Surface'])
        # Sorted alpha is confined to brief Red afterimages. Opaque original
        # figures keep their original material and geometry paths.
        mat.surface_render_method='BLENDED'
    else:mat.node_tree.links.new(emit.outputs[0],output.inputs['Surface'])
    return mat

def _disc(vertices,faces,point,radius,y,segments=16):
    base=len(vertices);x,z=point
    vertices.extend((x+radius*math.cos(math.tau*i/segments),y,z+radius*math.sin(math.tau*i/segments)) for i in range(segments))
    # Vertex order faces camera from -Y. Material does not backface-cull.
    faces.append(tuple(base+i for i in range(segments)))

def _stroke(vertices,faces,points,radius,y):
    for a,b in zip(points,points[1:]):
        dx,dz=b[0]-a[0],b[1]-a[1];length=max(math.hypot(dx,dz),1e-8)
        nx,nz=-dz/length*radius,dx/length*radius
        base=len(vertices)
        vertices.extend([(a[0]+nx,y,a[1]+nz),(a[0]-nx,y,a[1]-nz),
                         (b[0]-nx,y,b[1]-nz),(b[0]+nx,y,b[1]+nz)])
        faces.append((base,base+1,base+2,base+3))
    for point in points:_disc(vertices,faces,point,radius,y)

class StickFigure:
    """Reusable 8-object figure. update(pose) is valid in any frame order.

    name must be unique per lane/actor. Pose fields are documented by
    motion_fire.actor. Depth defaults to -.15, forward of scene props.
    Root may call hide() for actors that leave a camera instead of deleting.
    """
    def __init__(self,name,color='A59DA2',depth=-.15,collection=None):
        self.name=name;self.color=color;self.depth=depth
        self.collection=collection or bpy.context.scene.collection
        self.objects={}
        for part in ('glow','far','near','outline_inner','head_border','head','injury'):
            mesh=bpy.data.meshes.new(name+'_'+part+'_mesh')
            obj=bpy.data.objects.new(name+'_'+part,mesh)
            self.collection.objects.link(obj)
            self.objects[part]=obj

    def _set(self,part,vertices,faces,color):
        obj=self.objects[part]
        if not vertices:
            obj.hide_render=True;obj.hide_viewport=True;return
        mesh=obj.data;mesh.clear_geometry();mesh.from_pydata(vertices,[],faces);mesh.update()
        mat=material(color,getattr(self,'opacity',1.))
        if not mesh.materials:mesh.materials.append(mat)
        else:mesh.materials[0]=mat
        obj.hide_render=False;obj.hide_viewport=False

    def hide(self):
        for obj in self.objects.values():obj.hide_render=True;obj.hide_viewport=True

    def set_visible(self,value):
        if not value:self.hide()
        else:
            for obj in self.objects.values():
                obj.hide_render=len(obj.data.vertices)==0
                obj.hide_viewport=obj.hide_render

    def update(self,pose):
        if not pose.get('visible',True):self.hide();return
        self.opacity=pose.get('opacity',1.)
        p=pose['points'];color=pose.get('color',self.color);far=pose.get('far_color',color)
        y=pose.get('depth',self.depth);radius=pose.get('radius',.045)
        head_radius=pose.get('head_radius',.175)
        near_paths=[([p['hip'],p['shoulder'],p['head']] if pose.get('neck_bridge') else [p['hip'],p['shoulder']]),
                    [p['hip'],p['knee_r'],p['foot_r']],
                    [p['shoulder'],p['elbow_r'],p['hand_r']]]
        far_paths=[[p['hip'],p['knee_l'],p['foot_l']],
                   [p['shoulder'],p['elbow_l'],p['hand_l']]]
        if pose.get('afterimage'):
            vertices, faces = [], []
            for path in far_paths + near_paths:
                _stroke(vertices, faces, path, radius, y)
            head_loops = []
            _disc(vertices, head_loops, p['head'], head_radius, y, 32)
            _disc(vertices, head_loops, p['head'], head_radius * .89, y, 32)
            outer, inner = head_loops
            for index in range(len(outer)):
                end = (index + 1) % len(outer)
                faces.append((outer[index], outer[end], inner[end], inner[index]))
            # Draw the union once so the same ghost cannot self-blend at a joint.
            planar = [Vector((x, z)) for x, _, z in vertices]
            points_2d, _, triangles, _, _, face_sources = delaunay_2d_cdt(
                planar, [], faces, 0, 1e-5
            )
            silhouette = [face for face, sources in zip(triangles, face_sources) if sources]
            self.hide()
            self._set('near', [(point.x, y, point.y) for point in points_2d], silhouette, color)
            return
        outline=pose.get('outline',False);glow=pose.get('glow',False)
        vertices=[];faces=[]
        if glow:
            for path in far_paths+near_paths:_stroke(vertices,faces,path,radius*1.55,y+.012)
            _disc(vertices,faces,p['head'],head_radius*1.08,y+.012,40)
        self._set('glow',vertices,faces,pose.get('glow_color','FDC325'))
        vertices=[];faces=[]
        for index,path in enumerate(far_paths):
            path_y=.03 if index==0 and pose.get('pinned_leg') in ('l','both') else y+.006
            _stroke(vertices,faces,path,radius,path_y)
        self._set('far',vertices,faces,color if outline else far)
        vertices=[];faces=[]
        for index,path in enumerate(near_paths):
            path_y=.03 if index==1 and pose.get('pinned_leg') in ('r','both') else y
            _stroke(vertices,faces,path,radius,path_y)
        self._set('near',vertices,faces,color)
        vertices=[];faces=[]
        if outline:
            for path in far_paths+near_paths:_stroke(vertices,faces,path,radius*pose.get('outline_inner_ratio',.48),y-.006)
        self._set('outline_inner',vertices,faces,pose.get('outline_fill','171218'))
        vertices=[];faces=[]
        _disc(vertices,faces,p['head'],head_radius,y-.008,40)
        light_rim='D6CFD0' if color=='A59DA2' else ''.join(f'{round(int(color[i:i+2],16)*.65+255*.35):02X}' for i in (0,2,4))
        self._set('head_border',vertices,faces,color if outline or glow else light_rim)
        vertices=[];faces=[]
        _disc(vertices,faces,p['head'],head_radius*(pose.get('head_inner_ratio',.82) if outline else .93),y-.012,40)
        self._set('head',vertices,faces,pose.get('outline_fill','171218') if outline else color)
        vertices=[];faces=[]
        if pose.get('injured',False):
            side=pose.get('injured_leg','r')
            a,b=p['knee_'+side],p['foot_'+side]
            c=(a[0]+.28*(b[0]-a[0]),a[1]+.28*(b[1]-a[1]))
            d=(a[0]+.73*(b[0]-a[0]),a[1]+.73*(b[1]-a[1]))
            injury_y=.025 if pose.get('pinned_leg') in (side,'both') else y-.014
            _stroke(vertices,faces,[c,d],radius*1.03,injury_y)
            if pose['id']=='hero':
                h=p['head'];_stroke(vertices,faces,[(h[0]+.035,h[1]+.085),(h[0]+.064,h[1]-.025)],.019,y-.016)
                s=p['shoulder'];_stroke(vertices,faces,[(s[0]-.025,s[1]+.035),(s[0]+.055,s[1]-.012)],.018,y-.016)
        if pose.get('damage_marks'):
            h=p['head'];r=head_radius
            _stroke(vertices,faces,[(h[0]-.35*r,h[1]+.35*r),(h[0]+.12*r,h[1]+.04*r)],.012,y-.018)
            hand=p['hand_r']
            _stroke(vertices,faces,[hand,(hand[0]+.035,hand[1]+.025)],.010,y-.018)
        self._set('injury',vertices,faces,'531F25' if pose.get('damage_marks') else 'EA302A')

    def remove(self):
        for obj in self.objects.values():
            mesh=obj.data;bpy.data.objects.remove(obj,do_unlink=True)
            if mesh.users==0:bpy.data.meshes.remove(mesh)
        self.objects.clear()


def build_stick_figure(name,color='A59DA2',depth=-.15,collection=None):
    return StickFigure(name,color,depth,collection)
