import bpy, sys, pathlib, json, csv, hashlib, re, collections, array
from mathutils import Vector
out=pathlib.Path(sys.argv[sys.argv.index("--")+1]).resolve()
out.mkdir(exist_ok=True)
sc=bpy.context.scene
objs=sorted(sc.objects,key=lambda o:o.name)
def chain(o):
    a=[]
    while o is not None:
        a.append(o.name);o=o.parent
    return a[::-1]
paths={o.name:chain(o) for o in objs}
# Ordered, conservative keyword classification; unmatched geometry remains UNKNOWN.
rules=[
("creature_candidate",r"monster|giant|creature|qu[aá]i.?v[aậ]t|demon|beast"),
("bus_stop",r"bus.?stop|bus.?shelter|transit.?shelter"),
("street_light",r"street.?lam[pb]|street.?light|lamp.?post|light.?pole"),
("bench_seating",r"bench|seat|chair|sofa|couch"),
("trash_bin",r"trash|garbage|rubbish|dumpster|waste.?bin"),
("foliage",r"tree|foliage|bush|shrub|flower|plant|hedge|grass|leaf|leaves"),
("traffic_utility",r"traffic.?light|traffic.?sign|road.?sign|hydrant|manhole|utility|electri|power.?pole|bollard|mail.?box|signpost|drain"),
("vehicle",r"vehicle|truck|school.?bus|automobile|car.?body|car.?wheel|motorcycle|(?:^|[^a-z])car(?:[^a-z]|$)"),
("interior_prop",r"table|desk|bedroom|bed(?:[^a-z]|$)|cabinet|shelf|shelv|refriger|fridge|kitchen|clock|curtain|wardrobe|drawer|appliance"),
("road_junction",r"intersection|junction|crossroad|roundabout|crosswalk|(?:^|[^a-z])t.?junction"),
("road_sidewalk",r"streetmesh|sidewalk|curb|kerb|road|asphalt|lane|street.?mark|pavement"),
("park_recreation",r"playground|basketball|park|fountain|picnic|sports.?court"),
("architecture",r"bldg|building|facade|house|roof|window|door|wall|floor|balcon|awning|storefront|skyscraper"),
("terrain",r"terrain|baseplate|ground|landscape|waterchunk"),
("street_prop",r"planter|fence|railing|barrier|pole|sign|crate|barrel|pot|bollard|fire.?escape"),
("character_candidate",r"humanoid|avatar|character|(?:^|[^a-z])rig(?:[^a-z]|$)|(?:^|[^a-z])r6(?:[^a-z]|$)|(?:^|[^a-z])r15(?:[^a-z]|$)")
]
# Classify specific leaf names first, then nearest parent. Avoid treating whole city as a building.
def classify(o):
    chain=paths[o.name]
    path="/".join(chain)
    if len(chain)>1 and chain[1] in ("Giant Monster R6","Monster with jumpscare"):return "creature_candidate",chain[1]
    if path.startswith("Workspace/TempStorage/"):return "helper_storage","TempStorage"
    if "/Vehicles/" in path:return "vehicle","Vehicles"
    if "/Interior/" in path:return "interior_prop","Interior"
    if any(re.search(r"marigold|rhododendron|dogwood|mapleleaf|broadleaf|clover|fern|mountainlaurel|wildflower",p,re.I) for p in chain):return "foliage","botanical name"
    for p in chain[::-1]:
        for cat,pat in rules:
            if re.search(pat,p,re.I):return cat,p
    return "unknown",""
def geometry_key(m):
    h=hashlib.sha256()
    for coll,prop,width,code in [(m.vertices,"co",3,"f"),(m.loops,"vertex_index",1,"i"),(m.polygons,"loop_total",1,"i")]:
        a=array.array(code,[0])*(len(coll)*width)
        if a:coll.foreach_get(prop,a)
        h.update(a.tobytes())
    return h.hexdigest()
mesh_info={}
for o in objs:
    if o.type!="MESH" or o.data.as_pointer() in mesh_info:continue
    m=o.data;m.calc_loop_triangles()
    geo=geometry_key(m)
    mesh_info[m.as_pointer()]={"geometry_sha256":geo,"triangles":len(m.loop_triangles),"vertices":len(m.vertices),"mesh_name":m.name}
rows=[];variants={};catcounts=collections.Counter();catgeo=collections.defaultdict(set);creatures=[];characters=[]
for o in objs:
    p=paths[o.name];cat,match=classify(o)
    if cat=="creature_candidate":creatures.append({"object":o.name,"path":"/".join(p),"type":o.type})
    if cat=="character_candidate":characters.append({"object":o.name,"path":"/".join(p),"type":o.type})
    row={"object":o.name,"type":o.type,"parent":o.parent.name if o.parent else "","hierarchy":"/".join(p),"category":cat,"matched_name":match,"location":list(o.matrix_world.translation),"world_matrix":[list(v) for v in o.matrix_world],"dimensions":list(o.dimensions),"collections":[c.name for c in o.users_collection],"mesh_name":"","asset_id":"","geometry_sha256":"","triangles":0,"materials":[],"source_roblox_id":"","id_note":"Blender export name; Roblox asset ID not assumed"}
    if o.type=="MESH":
        mi=mesh_info[o.data.as_pointer()]
        mats=[s.material.name if s.material else "" for s in o.material_slots]
        # Exact geometry grouping; material names keep variants separate, so do not collapse differently textured models.
        variant=hashlib.sha256(json.dumps([mi["geometry_sha256"],mats],ensure_ascii=False).encode()).hexdigest()
        aid="MC-"+variant[:16]
        row.update(mesh_name=mi["mesh_name"],asset_id=aid,geometry_sha256=mi["geometry_sha256"],triangles=mi["triangles"],materials=mats)
        v=variants.setdefault(aid,{"asset_id":aid,**mi,"materials":mats,"count":0,"categories":collections.Counter(),"example_objects":[],"representative":o.name,"dimensions":list(o.dimensions),"hierarchy":row["hierarchy"]})
        v["count"]+=1;v["categories"][cat]+=1
        if len(v["example_objects"])<5:v["example_objects"].append(o.name)
        catcounts[cat]+=1;catgeo[cat].add(mi["geometry_sha256"])
    rows.append(row)
for v in variants.values():v["category"]=v["categories"].most_common(1)[0][0]
def writecsv(name,items):
    if not items:return
    with (out/name).open("w",newline="",encoding="utf-8-sig") as f:
        w=csv.DictWriter(f,fieldnames=list(items[0]));w.writeheader()
        for row in items:w.writerow({k:json.dumps(x,ensure_ascii=False) if isinstance(x,(list,dict)) else x for k,x in row.items()})
writecsv("MODERN_CITY_OBJECTS.csv",rows)
vs=sorted(variants.values(),key=lambda v:(v["category"],-v["count"],v["asset_id"]))
writecsv("MODERN_CITY_INVENTORY.csv",vs)
(out/"variants.json").write_text(json.dumps(vs,ensure_ascii=False,indent=2))
# Find bounded assembly candidates: a named parent with 2–60 mesh descendants, not whole district.
children=collections.defaultdict(list)
for o in objs:
    if o.parent:children[o.parent.name].append(o)
def mesh_desc(o,limit=61):
    found=[];stack=[o]
    while stack and len(found)<limit:
        x=stack.pop()
        if x.type=="MESH":found.append(x.name)
        stack.extend(children[x.name])
    return found
assemblies=[]
for o in objs:
    if not children[o.name] or o.type=="MESH":continue
    cat,match=classify(o)
    if cat=="unknown":continue
    m=mesh_desc(o)
    if 2<=len(m)<=60:
        assemblies.append({"name":o.name,"hierarchy":"/".join(paths[o.name]),"category":cat,"mesh_objects":m,"mesh_count":len(m)})
(out/"assemblies.json").write_text(json.dumps(assemblies,ensure_ascii=False,indent=2))
# Preserve candidate identification only; no source edits or usage.
(out/"creature_candidates.json").write_text(json.dumps({"name_matches":creatures,"other_character_matches":characters,"status":"NAME_MATCH_ONLY_REQUIRES_VISUAL_QA","source_modified":False},ensure_ascii=False,indent=2))
report={"source":bpy.data.filepath,"objects":len(rows),"mesh_objects":sum(catcounts.values()),"mesh_datablocks":len(mesh_info),"geometry_hashes":len({m["geometry_sha256"] for m in mesh_info.values()}),"mesh_material_variants":len(vs),"instance_triangles":sum(r["triangles"] for r in rows),"categories":{k:{"instances":v,"unique_geometry":len(catgeo[k])} for k,v in catcounts.most_common()},"assemblies":len(assemblies),"creature_name_matches":len(creatures),"character_name_matches":len(characters),"unknown_mesh_instances":catcounts["unknown"],"rights_status":"NOT_VERIFIED","source_modified":False,"note":"Keyword classification is provisional; source Roblox IDs unavailable from Blender names alone. No visual or functional PASS."}
(out/"inventory-summary.json").write_text(json.dumps(report,indent=2));print("INVENTORY_REPORT",json.dumps(report),flush=True)
