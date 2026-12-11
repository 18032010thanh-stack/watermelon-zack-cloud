"""Source-observed closed bonnet, acquired wheels, and absolute bus motion.

The frozen bus importer converted Roblox UnionOperation tire shells to boxes.
Replace only those wheel clusters with the already acquired Ivan Klus truck
tire/rim geometry.  No generated wheel primitive or source-video pixels are
used.  The replacement is disclosed in assets/bus_v8/provenance.json.
"""
from pathlib import Path
import math
import bpy
import numpy as np
import bmesh


BUS_SCALE = np.array((6/9.8168484, 16/45.8361313, 6.5/11.8820551))
ROLL_RADIUS = 1.8085 * BUS_SCALE[2]


def _triangle_key(points):
    # Native mesh validation can renumber polygons. Match original coordinates
    # instead of retaining stale polygon numbers in the Blender instance.
    return tuple(sorted(tuple(int(round(float(v)*10000)) for v in p) for p in points))


def build(R, acquired_bus, prop_root):
    """Called after the existing acquired-bus paint/stray-face repair."""
    import sets as S
    folder=Path(R.STATE['project_root'])/'r01_newspaper/assets/bus_v8'
    model_folder=Path(S._models().MODELS)/'9680600452'
    src=np.load(model_folder/'model.npz')
    selected=np.load(folder/'wheel_face_selection.npz')['face_indices']
    keys={_triangle_key(src['solid_v'][face]) for face in src['solid_f'][selected]}
    removed=0
    for ob in acquired_bus.children_recursive:
        if ob.type!='MESH' or 'solid' not in ob.name:continue
        # The calling adapter already made this mesh instance-local.
        mesh=ob.data;bad=[]
        for p in mesh.polygons:
            if len(p.vertices)==3 and _triangle_key([mesh.vertices[i].co for i in p.vertices]) in keys:
                bad.append(p.index)
        if bad:
            bm=bmesh.new();bm.from_mesh(mesh);bm.faces.ensure_lookup_table()
            bmesh.ops.delete(bm,geom=[bm.faces[i] for i in bad],context='FACES')
            bm.to_mesh(mesh);bm.free();mesh.update();removed+=len(bad)
    if removed<300:
        raise RuntimeError('Bus wheel source geometry changed; expected native wheel clusters, removed '+str(removed))

    geometry=np.load(folder/'acquired_truck_wheel.npz')
    tire=R.material('bus_acquired_tire_v8','#101214',.89)
    rim=R.material('bus_acquired_rim_v8','#23272b',.49)
    roots=[]
    # Original axle centres. The rear dual wheels retain their original
    # positions; circular Y/Z fit compensates the body's nonuniform scale.
    centers=[(-3.5448,-6.7422,1.8085,1.0),
             (-2.3472,-6.7422,1.8085,1.0),
             ( 2.8908,-6.7404,1.8088,1.0),
             ( 4.0869,-6.7424,1.8088,1.0),
             (-3.0025,18.4133,1.8761,.970),
             ( 3.7589,18.4014,1.8765,.970)]
    for i,(x,y,z,radius_factor) in enumerate(centers):
        center=np.array((x,y,z))*BUS_SCALE
        pivot=R.empty('bus_acquired_wheel_%d_v8'%i,tuple(center),prop_root)
        diameter=2*ROLL_RADIUS*radius_factor
        width=.745 if i<4 else .726
        v=geometry['tire_v']*np.array((width,diameter,diameter))
        body=R.mesh('bus_acquired_tire_%d_v8'%i,v.tolist(),geometry['tire_f'].tolist(),tire,parent=pivot)
        for poly in body.data.polygons:poly.use_smooth=True
        for side in (-1,1):
            rv=geometry['rim_v']*np.array((.072,diameter*.48,diameter*.48))
            rv[:,0]+=side*(width/2+.02)
            cap=R.mesh('bus_acquired_rim_%d_%d_v8'%(i,side),rv.tolist(),geometry['rim_f'].tolist(),rim,parent=pivot)
            for poly in cap.data.polygons:poly.use_smooth=True
        pivot['source']='Fire Truck by Ivan Klus, CC BY 3.0; original acquired tire/rim topology'
        pivot['roll_radius_ratio']=radius_factor
        roots.append(pivot)
    R.STATE['set_handles']['bus_wheels_v8']=roots
    R.STATE['bus_wheel_repair_removed_faces_v8']=removed
    # The source repair shot has a closed bonnet. Keep the acquired body intact;
    # the prior -58-degree opening channel was not supported by the video.
    R.STATE['set_handles'].pop('bus_hood',None)


def update(R, channels):
    # No accumulated rotation: native shards can start at any absolute frame.
    angle=-math.radians(float(channels.get('bus_wheel_deg',0)))
    for pivot in R.STATE['set_handles'].get('bus_wheels_v8',[]):
        pivot.rotation_euler=(angle/float(pivot.get('roll_radius_ratio',1)),0,0)


def pipe_wrench(R, parent):
    """Actual acquired Stillson wrench, red paint and original metal jaw."""
    from imported_props_v7 import fitted_mesh
    root=fitted_mesh(R,'bus_v8/pipe-wrench.glb','bus_pipe_wrench_v8',
                     (.39,.12,1.36),rotation=(0,-90,0),loc=(0,0,-.32),parent=parent)
    paint=R.material('bus_wrench_red_paint_v8','#8d2533',.38)
    for ob in root.children_recursive:
        if ob.type!='MESH':continue
        # Geometry carries the original body/jaw/nut separation and textures.
        for i,ma in enumerate(list(ob.data.materials)):
            if ma and 'body_pbr' in ma.name:
                ob.data=ob.data.copy();ob.data.materials[i]=paint
    root['source']='https://grab3d.com/models/tools/pipe-wrench/'
    root['license']='CC0-1.0'
    return root
