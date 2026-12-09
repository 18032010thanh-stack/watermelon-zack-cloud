import sys,pathlib,json,csv,re,math,collections
sys.path.insert(0,str(pathlib.Path(__file__).parent))
from common import *
from mathutils.bvhtree import BVHTree
out,inv,loc=map(pathlib.Path,sys.argv[sys.argv.index("--")+1:]);out.mkdir(exist_ok=True)
sc=bpy.context.scene;rows=list(csv.DictReader(findfile(inv,"MODERN_CITY_OBJECTS.csv").open(encoding="utf-8-sig")))
assert len(rows)==len(sc.objects),(len(rows),len(sc.objects))
maps=json.loads(findfile(loc,"LOCATION_MAP.json").read_text())
# Build a road-only BVH from actual world triangles. Road mesh names are evidence, not a navmesh.
roadroot=sc.objects["StreetMeshes"];verts=[];faces=[]
for o in mesh_desc(roadroot):
    m=o.data;m.calc_loop_triangles();base=len(verts);verts.extend(o.matrix_world@v.co for v in m.vertices)
    faces.extend(tuple(base+i for i in t.vertices) for t in m.loop_triangles)
road_bvh=BVHTree.FromPolygons(verts,faces,all_triangles=True)
def ground(x,y,z):
    p,n,i,d=road_bvh.ray_cast(Vector((x,y,z)),Vector((0,0,-1)),10000)
    return None if p is None else float(p.z)
roads={r["root"]:r for r in maps["roads"]}
links=[]
for a,b in maps["road_aabb_candidate_links"]:
    if a not in roads or b not in roads:continue
    u,v=roads[a],roads[b];p=Vector(u["center"]);q=Vector(v["center"]);dist=math.hypot(q.x-p.x,q.y-p.y)
    if dist<.01:continue
    # Sample true mesh support along candidate connection, center and transverse offsets.
    normal=Vector((-(q.y-p.y),q.x-p.x,0)).normalized();z=max(u["max"][2],v["max"][2])+100
    samples=max(3,min(80,math.ceil(dist/2)+1));offsets=[0,-1.5,1.5,-3,3]
    heights={}
    for offset in offsets:
        hs=[]
        for i in range(samples):
            r=p.lerp(q,i/(samples-1))+normal*offset
            hs.append(ground(r.x,r.y,z))
        heights[str(offset)]={"supported":sum(h is not None for h in hs),"total":samples,"largest_step":max((abs(y-x) for x,y in zip(hs,hs[1:]) if x is not None and y is not None),default=None)}
    # Obstructions at provisional torso height. Excludes nothing, may hit terrain/vehicle/road.
    dg=bpy.context.evaluated_depsgraph_get();g=ground(p.x,p.y,z);block=None
    if g is not None:
        start=Vector((p.x,p.y,g+2.5));d=Vector((q.x-p.x,q.y-p.y,0))
        hit,where,n,idx,obj,mat=sc.ray_cast(dg,start,d.normalized(),distance=dist)
        if hit:block={"object":obj.name,"hierarchy":hierarchy(obj),"position":list(where)}
    links.append({"a":a,"b":b,"length_source_units":dist,"samples":heights,"center_supported":heights["0"]["supported"]==samples,"obstruction_at_provisional_height":block,"status":"CANDIDATE_SUPPORT_ONLY" if heights["0"]["supported"]==samples and block is None else "REVIEW"})
graph=collections.defaultdict(set)
for l in links:
    if l["status"]=="CANDIDATE_SUPPORT_ONLY":graph[l["a"]].add(l["b"]);graph[l["b"]].add(l["a"])
components=[];left=set(roads)
while left:
    seed=min(left);stack=[seed];seen={seed}
    while stack:
        for n in graph[stack.pop()]:
            if n not in seen:seen.add(n);stack.append(n)
    left-=seen;components.append(sorted(seen))
dump(out/"ROUTE_GEOMETRY_AUDIT.json",{"road_mesh_triangles":len(faces),"links":links,"components":sorted(components,key=len,reverse=True),"units":"source Blender units; author engine 1 stud=1 Blender unit, source city calibration not confirmed","warning":"Discrete support rays and one horizontal centerline ray are screening only, not full swept-volume avatar/vehicle navigation. Sidewalk and road-marking meshes may overlap. No route PASS."})
buildings=[]
for r in maps["buildings"]:
    root=sc.objects[r["root"]];ms=mesh_desc(root)
    interior=[x for x in ms if "/Interior/" in hierarchy(x)]
    glass=[]
    for x in ms:
        if re.search("glass|window|glazing",x.name,re.I) or any(s.material and re.search("glass|window",s.material.name,re.I) for s in x.material_slots):glass.append(x.name)
    buildings.append({"id":r["id"],"root":root.name,"bounds":[r["min"],r["max"]],"meshes":len(ms),"interior_named_meshes":len(interior),"window_glass_candidate_count":len(glass),"window_examples":glass[:12],"role":"EXISTING_INTERIOR_CANDIDATE" if interior else "WINDOW_REVIEW" if glass else "EXTERIOR_OR_BACKGROUND","status":"HOLD_VISUAL_ACCESS_AND_TRANSPARENCY"})
dump(out/"BUILDING_ROLE_AUDIT.json",buildings)
unknown=[r for r in rows if r["category"]=="unknown" and r["type"]=="MESH"]
dump(out/"UNRESOLVED_OBJECTS.json",[detail(sc.objects[r["object"]]) for r in unknown])
# Use prior representative roots. Native source IDs are not guessed.
targets=["parkBench_A","Bus_Stop_01_A","StreetLamp_A","Streetlamp_B","trashCan_a","dumpster","hydrant","mailBox","newPaperStand","BeechwoodTree_Var02","DogwoodTree_Var01","MapleLeafTreeVar01","BroadLeafTree_Var01","RhododendronVar01","MountainLaurelBush_Var01","Marigold_A","cafeSet","Kitchen_DiningChair","Kitchen_BarStool","Furniture_Console_A","Furniture_Kitchen_LowerCabinetDoors_Sink","Piano","DiningRoom_Hutch","Sedan (red)","Sedan (white)","Giant Monster R6","Monster with jumpscare","t_intersection","road_straight","sidewalk","17_bldg","44_BLDG","HelperGUI"]
interior=["Cabinets_Bar","SmallerSink-LowerCabinet","Lower_fridge_WetBar","Lower-SingleCabinetDrawers","Furniture_Kitchen_IslandPanel","cafeTableRound_a","Table_Lamp_SG_On","Bankers_Lamp_on","DinnerwareSet_1","Radio","Door_Interior_Frame_A_Static","CeilingLight","Apothecary_Counter","Metal Shelf"]
ledger=[]
for prefix,names,run in [("MC-R",targets,47660689404),("MC-I",interior,47665088999)]:
    for i,name in enumerate(names,1):
        o=sc.objects.get(name);code=f"{prefix}-{i:03}"
        rec={"id":code,"name":name,"evidence_run":run,"source":"Modern City original","rights":"HOLD_UNVERIFIED","role":"RESERVE" if name in targets[25:27] else "NATIVE_CANDIDATE","status":"HOLD","score_total":None,"score_reason":"Section 19 requires role-specific scale/function/material/style/cost evidence; do not assign arbitrary points."}
        if o:rec.update(detail(o));rec["status"]="HOLD_ROLE_SCALE_RIGHTS"
        else:rec["status"]="HOLD_EXACT_ROOT_NOT_FOUND"
        ledger.append(rec)
dump(out/"ASSET_ROLE_LEDGER.json",ledger)
# Asset matrix actual identifiers, measured data and unresolved criteria.
with (out/"ASSET_ROLE_LEDGER.csv").open("w",newline="",encoding="utf-8-sig") as f:
    w=csv.writer(f);w.writerow(["ID","Name","Hierarchy","XYZ source units","Pivot","Triangles","Materials","Rights","Role","Status","Geometry/25","Function/20","Scale/15","Materials/15","Style/15","Cost/10","Total","Evidence run"])
    for r in ledger:w.writerow([r["id"],r["name"],r.get("hierarchy",""),json.dumps(r.get("dimensions")),json.dumps(r.get("pivot")),r.get("stats",{}).get("triangles"),";".join(r.get("materials",[])),r["rights"],r["role"],r["status"],"HOLD","HOLD","HOLD","HOLD","HOLD","HOLD","",r["evidence_run"]])
# Foliage root inventory, not all leaf meshes or whole park as one tree.
foliage=[]
pattern=re.compile(r"^(BeechwoodTree|DogwoodTree|MapleLeafTree|BroadLeafTree|Rhododendron|MountainLaurelBush|Marigold)")
for o in sorted(sc.objects,key=lambda x:x.name):
    if pattern.match(o.name) and not any(pattern.match(p.name) for p in ([o.parent] if o.parent else [])):
        d=detail(o)
        if d["bounds"]:foliage.append(d)
dump(out/"NATIVE_FOLIAGE_ROOTS.json",foliage)
dump(out/"AB_SUMMARY.json",{"roads":len(roads),"tested_candidate_links":len(links),"supported_unobstructed_samples":sum(l["status"]=="CANDIDATE_SUPPORT_ONLY" for l in links),"components":len(components),"buildings":len(buildings),"named_interior_buildings":sum(r["interior_named_meshes"]>0 for r in buildings),"unknown_meshes":len(unknown),"ledger_assets":len(ledger),"foliage_named_roots":len(foliage),"avatar_scale":"HOLD actual Bo avatar.json not in author repo; rig torso center 3 studs, engine 1 stud=1 unit; source scale not verified","formal_G2":"HOLD"})
print("AB_COMPLETE",flush=True)
