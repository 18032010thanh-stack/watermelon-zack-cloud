"""Read-only geometry evidence for both stories. Run on original kitchen.blend."""
import bpy, json, sys
from pathlib import Path
from mathutils import Vector

NAMES = ('Floor','Table','Rug','ChairBack1','ChairBack2','ChairFront','FridgeBody','P_wooden_spoon','Mom_rig','Kid_rig')
def meshes(root):
    return [o for o in [root,*root.children_recursive] if o.type == 'MESH']
def bounds(root, dep):
    points = []
    for ob in meshes(root):
        ev = ob.evaluated_get(dep)
        mesh = ev.to_mesh()
        try:
            points.extend(ev.matrix_world @ v.co for v in mesh.vertices)
        finally:
            ev.to_mesh_clear()
    if not points:
        raise ValueError('No evaluated mesh: ' + root.name)
    return [[min(p[i] for p in points) for i in range(3)],
            [max(p[i] for p in points) for i in range(3)]]
def intersections(root, dep, x, y, z, sign):
    hits = []
    for ob in meshes(root):
        ev = ob.evaluated_get(dep)
        inv = ev.matrix_world.inverted()
        hit, point, _, _ = ev.ray_cast(inv @ Vector((x,y,z)), inv.to_3x3() @ Vector((0,0,sign)))
        if hit:
            hits.append((ev.matrix_world @ point).z)
    return hits
def main():
    bpy.context.view_layer.update()
    dep = bpy.context.evaluated_depsgraph_get()
    roots = {n:bpy.data.objects[n] for n in NAMES}
    boxes = {n:bounds(o,dep) for n,o in roots.items()}
    def grid(name, sign):
        lo, hi = boxes[name]
        z = lo[2]-.01 if sign==1 else hi[2]+.01
        result = []
        for i in range(1,8):
            for j in range(1,8):
                x = lo[0]+(hi[0]-lo[0])*i/8
                y = lo[1]+(hi[1]-lo[1])*j/8
                hits = intersections(roots[name],dep,x,y,z,sign)
                result.append([x,y,(min(hits) if sign==1 else max(hits)) if hits else None])
        return result
    report = {
        'status':'MEASURED REST GEOMETRY ONLY; animation, contacts and visual QA pending',
        'world_bounds_m':boxes,
        'table_underside_samples':grid('Table',1),
        'chair_downward_samples':{n:grid(n,-1) for n in ('ChairBack1','ChairBack2','ChairFront')},
        'episode01_pending':['swept kid crawl collision','actual seat contact','spoon and knuckle impact','visual review'],
        'episode02_pending':['rug and chair swept bounds','hand contact','foot planting','visual review']
    }
    if not any(r[2] is not None for r in report['table_underside_samples']):
        raise RuntimeError('Table underside not found')
    Path(sys.argv[sys.argv.index('--')+1]).write_text(json.dumps(report,indent=2)+'\n')
if __name__ == '__main__':
    main()
