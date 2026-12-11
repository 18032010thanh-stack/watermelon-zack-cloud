"""Small-prop integration using acquired meshes; never procedural substitutes."""
import math


def fitted_mesh(R, filename, name, dimensions, rotation=(0,0,0), loc=(0,0,0), parent=None):
    """Orient an acquired mesh, fit its existing vertices, retain a floor anchor."""
    import bpy
    from mathutils import Vector
    from full_sets import asset
    root=R.empty(name)
    fit=R.empty(name+'_fit',parent=root)
    imported=asset(filename,1)
    imported.parent=fit
    imported.rotation_euler=tuple(math.radians(v) for v in rotation)
    bpy.context.view_layer.update()
    inverse=root.matrix_world.inverted()
    points=[inverse @ child.matrix_world @ Vector(corner)
            for child in imported.children_recursive if child.type=='MESH'
            for corner in child.bound_box]
    if not points:raise ValueError('Acquired prop contains no mesh: '+filename)
    low=Vector(tuple(min(p[i] for p in points) for i in range(3)))
    high=Vector(tuple(max(p[i] for p in points) for i in range(3)))
    span=high-low
    if min(span)<1e-7:raise ValueError('Degenerate acquired prop: '+filename)
    factors=Vector(tuple(dimensions[i]/span[i] for i in range(3)))
    fit.scale=factors
    fit.location=(-(low.x+high.x)*factors.x/2,
                  -(low.y+high.y)*factors.y/2,-low.z*factors.z)
    root.parent=parent
    root.location=loc
    for i,child in enumerate(root.children_recursive):child.name=name+'_%03d'%i
    root['source_file']=filename
    root['geometry_origin']='Acquired mesh; only orientation and nonuniform fit'
    return root


def recolor(R, root, material):
    for child in root.children_recursive:
        if child.type=='MESH':
            child.data=child.data.copy()
            child.data.materials.clear()
            child.data.materials.append(material)


def paperboat(R, name='paperboat_imported', loc=(0,0,0), parent=None):
    root=fitted_mesh(R,'paperboat_vinish.glb',name,(1.6,.6,.38),
                     rotation=(0,0,90),loc=loc,parent=parent)
    # Preserve the acquired folded topology. The source story uses newspaper,
    # so remove the source model's decorative blue hull through material only.
    recolor(R,root,R.material('imported_folded_paper_v7','#efe9d8',.9))
    root['source_creator']='vinish.dev'
    root['source_license']='CC-BY-4.0'
    return root


def ticket(R, name='ticket_imported', parent=None):
    root=fitted_mesh(R,'ticket_page_quaternius.glb',name,(1,.03,.5),
                     rotation=(90,0,0),parent=parent)
    recolor(R,root,R.image_material('ticket_face_v7.png'))
    # Project the typography on the original imported page's XY faces.
    for child in root.children_recursive:
        if child.type!='MESH':continue
        xs=[v.co.x for v in child.data.vertices];ys=[v.co.y for v in child.data.vertices]
        xmin,xmax=min(xs),max(xs);ymin,ymax=min(ys),max(ys)
        uv=child.data.uv_layers.new(name='R01_ticket_face_v7')
        child.data.uv_layers.active=uv
        for polygon in child.data.polygons:
            for li in polygon.loop_indices:
                co=child.data.vertices[child.data.loops[li].vertex_index].co
                uv.data[li].uv=((co.x-xmin)/(xmax-xmin),(co.y-ymin)/(ymax-ymin))
    root['source_creator']='Quaternius'
    root['source_license']='CC0'
    root['source_derivative']='One original Beige page component from Book4_Closed'
    return root


def book(R, name='book_imported', parent=None):
    root=fitted_mesh(R,'book_quaternius.glb',name,(1.3,1.7,.16),
                     rotation=(0,90,90),parent=parent)
    root['source_creator']='Quaternius'
    root['source_license']='CC0'
    return root


def torch(R, name='torch_imported', parent=None):
    root=fitted_mesh(R,'torch_wooden_quaternius.glb',name,(.314384,.287977,1.85),parent=parent)
    root['source_creator']='Quaternius'
    root['source_license']='CC0'
    return root


def padlock(R, name='padlock_imported', parent=None):
    root=fitted_mesh(R,'padlock_quaternius.glb',name,(.7,.25,.975),
                     loc=(0,0,-.325),parent=parent)
    root['source_creator']='Quaternius'
    root['source_license']='CC0'
    return root


def backpack(R, name='backpack_imported', loc=(0,0,0), parent=None):
    from full_sets import asset
    ob=asset('backpack_jtoastie.glb',1.7)
    ob.name=name
    # Source front is -X and straps face +X. Rotate the real mesh so its
    # pocket faces away from the character's -Y back; preserve the same
    # body/ground/hand anchor envelope as the replaced proxy.
    fac=1.7/1.460846
    ob.scale=(.72/(.925922*fac),1.55/(1.363894*fac),1)
    ob.rotation_euler.z=math.pi/2
    ob.parent=parent;ob.location=loc
    body=R.material('backpack_imported_yellow_v7','#f1df1d',.48)
    trim=R.material('backpack_imported_trim_v7','#d9c21a',.53)
    for i,child in enumerate(ob.children_recursive):
        child.name=name+'_%03d'%i
        if child.type!='MESH':continue
        child.data=child.data.copy()
        for j,ma in enumerate(list(child.data.materials)):
            if ma and 'silver' in ma.name.lower():continue
            child.data.materials[j]=trim if ma and 'brown2' in ma.name.lower() else body
    ob['source_file']='backpack_jtoastie.glb'
    ob['source_creator']='J-Toastie'
    ob['source_license']='CC-BY-3.0'
    return ob
