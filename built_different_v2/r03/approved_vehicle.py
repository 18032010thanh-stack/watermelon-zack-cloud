"""Runtime adapter for reviewed and normalized Tesla assets only.
A missing or unapproved asset is a hard blocker, never a procedural substitute.
"""
import os,json,pathlib,hashlib,math
from models import bpy,S,empty,Vector
from mathutils import Matrix
BASE=pathlib.Path(os.environ.get("BUILT_R03_ASSET_DIR","built_different_v2/r03/approved_assets"))
NEEDS={"BD01":["Roadster"],"BD04":["Roadster"],"BD05":["Roadster"],"BD10":["Model S","Model 3","Cybertruck"],"BD14":["Roadster"]}
def manifest():
    path=BASE/"manifest.json"
    if not path.is_file():
        raise RuntimeError("R03_ASSET_BLOCKED: approved vehicle manifest missing")
    return json.loads(path.read_text())
def entry_for(kind):
    d=manifest()["vehicles"][kind]
    required=["visual_qa","provenance_qa","rights_qa","wheel_qa","import_qa"]
    release_ok=d.get("status")=="ASSET_READY" and all(d.get(k)=="PASS" for k in required)
    # Explicit candidate mode is only for isolated preview workflows.
    # Release planning must reject CANDIDATE_BUNDLE_QA_ONLY manifests.
    qa_only=(os.environ.get("BUILT_R03_CANDIDATE_QA")=="1"
        and d.get("status")=="CANDIDATE_BUNDLE_QA_ONLY"
        and d.get("import_qa")=="PASS"
        and d.get("provenance_qa")=="PASS_SOURCE_SCREENING"
        and d.get("rights_qa")=="PASS_CC_BY_4_0_DECLARED"
        and d.get("wheel_qa")=="GEOMETRY_AND_PIVOT_PASS_MOTION_PENDING")
    if not release_ok and not qa_only:
        raise RuntimeError("R03_ASSET_BLOCKED: "+kind+" missing reviewed acceptance")
    if d.get("public_artifact_redistribution") is not True:
        raise RuntimeError("R03_ASSET_BLOCKED: public GitHub artifact rights not cleared")
    path=(BASE/d["blend"]).resolve()
    if not path.is_relative_to(BASE.resolve()) or not path.is_file():
        raise RuntimeError("R03_ASSET_BLOCKED: invalid bundle path")
    if hashlib.sha256(path.read_bytes()).hexdigest()!=d["sha256"]:
        raise RuntimeError("R03_ASSET_BLOCKED: bundle checksum mismatch")
    if d.get("front_axis")!="-X" or d.get("up_axis")!="Z":
        raise RuntimeError("R03_ASSET_BLOCKED: orientation not verified")
    assert len(d["wheel_names"])==4
    assert len(d["wheel_radii"])==4 and min(d["wheel_radii"])>0
    return d,path
def require_scene_assets(scene):
    for kind in NEEDS.get(scene,[]):entry_for(kind)
class Car:
    def __init__(self,kind,loc=(0,0,0),scale=1):
        d,p=entry_for(kind)
        # Approved .blend is made by our own normalized import pipeline, not downloaded
        # from an untrusted author. Explicitly load only the reviewed asset collection.
        with bpy.data.libraries.load(str(p),link=False) as (src,dst):
            assert d["collection"] in src.collections
            dst.collections=[d["collection"]]
        col=dst.collections[0];S.collection.children.link(col)
        self.root=empty(kind+" R03",loc)
        self.kind=kind;self.root.scale=(scale,)*3
        objects=set(col.all_objects)
        wheels={n:next((o for o in objects if o.name==n or o.name.startswith(n+".")),None) for n in d["wheel_names"]}
        # Manifest names may be suffixed when another instance is appended.
        assert all(wheels.values()) and len(set(wheels.values()))==4
        for o in objects:
            if o.parent not in objects:
                world=o.matrix_world.copy();o.parent=self.root;o.matrix_parent_inverse=Matrix.Identity(4);o.matrix_basis=world
        self.wheels=[wheels[n] for n in d["wheel_names"]]
        self.radii=[float(v) for v in d["wheel_radii"]]
        self.stage_scale=float(scale)
        self.base=[o.rotation_euler.copy() for o in self.wheels]
    def roll(self,distance):
        # Positive travelled stage distance means forward along local -X.
        # At the bottom of the tire, surface velocity must oppose root motion.
        # Compensate for instance scale to maintain correct rolling radius.
        for o,base,r in zip(self.wheels,self.base,self.radii):
            o.rotation_euler=base.copy();o.rotation_euler.y-=distance/(r*self.stage_scale)
