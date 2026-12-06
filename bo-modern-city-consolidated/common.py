import bpy,math,json,pathlib,collections
from mathutils import Vector
def hierarchy(o):
    p=[]
    while o is not None:p.append(o.name);o=o.parent
    return "/".join(p[::-1])
def subtree(o):return [o]+list(o.children_recursive)
def mesh_desc(o):return [x for x in subtree(o) if x.type=="MESH"]
def bounds(os):
    pts=[o.matrix_world@Vector(p) for o in os if o.type=="MESH" for p in o.bound_box]
    if not pts:return None
    return [[min(p[k] for p in pts) for k in range(3)],[max(p[k] for p in pts) for k in range(3)]]
def stat(os):
    ms=[o for o in os if o.type=="MESH"];counts={}
    for o in ms:
        k=o.data.as_pointer()
        if k not in counts:o.data.calc_loop_triangles();counts[k]=len(o.data.loop_triangles)
    return {"objects":len(os),"meshes":len(ms),"mesh_datablocks":len(counts),"triangles":sum(counts[o.data.as_pointer()] for o in ms),"visible_render_flag_meshes":sum(not o.hide_render for o in ms),"visible_render_flag_triangles":sum(counts[o.data.as_pointer()] for o in ms if not o.hide_render)}
def dump(p,x):pathlib.Path(p).write_text(json.dumps(x,indent=2,ensure_ascii=False))
def findfile(folder,name):
    found=list(pathlib.Path(folder).rglob(name))
    if len(found)!=1:raise RuntimeError("Expected exactly one "+name+": "+str(found))
    return found[0]
def pointer_refs(o):
    refs=[]
    for typ,items in (("constraint",o.constraints),("modifier",o.modifiers)):
        for item in items:
            for p in item.bl_rna.properties:
                if p.type!="POINTER" or p.identifier=="rna_type":continue
                try:
                    v=getattr(item,p.identifier)
                    if isinstance(v,(bpy.types.Object,bpy.types.Collection)):refs.append({"kind":typ,"name":item.name,"property":p.identifier,"target":v.name})
                except Exception:pass
    if o.instance_collection:refs.append({"kind":"instance_collection","target":o.instance_collection.name})
    return refs
def detail(o):
    os=subtree(o);ms=mesh_desc(o);bb=bounds(ms)
    mats=sorted({s.material.name for x in ms for s in x.material_slots if s.material})
    return {"name":o.name,"hierarchy":hierarchy(o),"pivot":list(o.matrix_world.translation),"bounds":bb,"dimensions":[bb[1][i]-bb[0][i] for i in range(3)] if bb else None,"stats":stat(os),"materials":mats,"collection_membership":[c.name for c in o.users_collection],"hide_render":o.hide_render,"hide_viewport":o.hide_viewport,"animation_or_constraints":sum(bool(x.animation_data or x.constraints) for x in os),"reference_edges":[{"object":x.name,**r} for x in os for r in pointer_refs(x)]}
