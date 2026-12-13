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
        # Libraries load stores local basis; matrix_world is not reliable until
        # the appended collection has been evaluated. Use saved unparented
        # transforms, not stale world matrices. Reject external parent links.
        bpy.context.view_layer.update()
        for o in objects:
            if o.parent not in objects:
                assert o.parent is None,(kind,o.name,"external parent in normalized bundle")
                local=o.matrix_basis.copy()
                o.parent=self.root;o.matrix_parent_inverse=Matrix.Identity(4);o.matrix_basis=local
        bpy.context.view_layer.update()
        self.wheels=[wheels[n] for n in d["wheel_names"]]
        # Verify exact vertex bounds in vehicle-local coordinates after append.
        # R03 roadster manifest uses conservative local boxes; modern manifests
        # use actual vertices. Both must retain correct car-sized dimensions.
        import numpy as np
        inv=self.root.matrix_world.inverted()
        pts=[]
        for o in objects:
            if o.type!="MESH" or not len(o.data.vertices):continue
            arr=np.empty(len(o.data.vertices)*3,dtype=np.float32);o.data.vertices.foreach_get("co",arr)
            M=np.array(inv@o.matrix_world,dtype=np.float64)
            xyz=arr.reshape((-1,3))@M[:3,:3].T+M[:3,3]
            pts.append((xyz.min(axis=0),xyz.max(axis=0)))
        lo=np.min([p[0] for p in pts],axis=0);hi=np.max([p[1] for p in pts],axis=0)
        size=hi-lo
        assert abs(size[0]-d["normalized_bbox"][0])<.10,(kind,"appended length",size.tolist())
        assert 1.5<size[1]<2.7 and .85<size[2]<2.4,(kind,"appended geometry bounds",size.tolist())
        assert lo[2]>-.075 and lo[2]<.075,(kind,"appended ground",lo.tolist())
        # Confirm each wheel center exactly matches the reviewed bundle data.
        for wheel,expected in zip(self.wheels,d["wheel_report"]):
            center=inv@wheel.matrix_world.translation
            assert (center-Vector(expected["center"])).length<.005,(kind,wheel.name,"wheel pivot moved")
        self.append_receipt={"bounds":size.tolist(),"lowest_z":float(lo[2]),"mesh_count":len(pts)}
        print("R03 append verification",kind,self.append_receipt,flush=True)
        self.radii=[float(v) for v in d["wheel_radii"]]
        self.stage_scale=float(scale)
        self.stage_origin=self.root.location.copy()
        self.motion_scope="STATIONARY_ASSEMBLY" if kind=="Cybertruck" else "ROLLING_VEHICLE"
        # Car tracking views can look far to either side; extend only the
        # horizontal sky dimension without changing its color-height profile.
        sky_plane=bpy.data.objects.get("Huge gradient backdrop")
        if sky_plane and sky_plane.dimensions.x<420:
            sky_plane.dimensions.x=420
        self.qa_mode=os.environ.get("BUILT_R03_CANDIDATE_QA")=="1"
        self.base=[o.rotation_euler.copy() for o in self.wheels]
    def roll(self,distance):
        # Cybertruck's imported tire tread is not radially uniform through a
        # full turn. Use it at the stationary factory assembly station; two
        # sedan models continue moving. No hidden sliding, no fake wheel pass.
        if self.kind=="Cybertruck":
            self.root.location=self.stage_origin.copy()
            self.root.location.z=.005
            for wheel,base in zip(self.wheels,self.base):
                wheel.rotation_euler=base.copy()
            if self.qa_mode:
                import numpy as np
                bpy.context.view_layer.update()
                gaps=[]
                for wheel in self.wheels:
                    low=float("inf")
                    for m in wheel.children_recursive:
                        if m.type!="MESH" or not len(m.data.vertices):continue
                        buf=np.empty(len(m.data.vertices)*3,dtype=np.float32);m.data.vertices.foreach_get("co",buf)
                        W=np.array(m.matrix_world,dtype=np.float64)
                        low=min(low,float((buf.reshape((-1,3))@W[2,:3]+W[2,3]).min()))
                    assert -.025<=low<=.04,(self.kind,wheel.name,"stationary contact",low)
                    gaps.append(round(low,6))
                print("R03 stationary assembly contact",self.kind,gaps,flush=True)
            return
        # Positive travelled stage distance means forward along local -X.
        # At the bottom of the tire, surface velocity must oppose root motion.
        # Compensate for instance scale to maintain correct rolling radius.
        for o,base,r in zip(self.wheels,self.base,self.radii):
            o.rotation_euler=base.copy();o.rotation_euler.y-=distance/(r*self.stage_scale)
        if self.qa_mode:
            import numpy as np
            bpy.context.view_layer.update()
            gaps=[]
            for o,base,r in zip(self.wheels,self.base,self.radii):
                angle=o.rotation_euler.y-base.y
                assert abs(angle*r*self.stage_scale+distance)<1e-5
                low=float("inf")
                for m in o.children_recursive:
                    if m.type!="MESH" or not len(m.data.vertices):continue
                    buf=np.empty(len(m.data.vertices)*3,dtype=np.float32)
                    m.data.vertices.foreach_get("co",buf)
                    W=np.array(m.matrix_world,dtype=np.float64)
                    z=buf.reshape((-1,3))@W[2,:3]+W[2,3]
                    low=min(low,float(z.min()))
                assert -.035<=low<=.075,(self.kind,o.name,"rolling contact",low)
                gaps.append(round(low,6))
            print("R03 rolling contact",self.kind,round(float(distance),5),gaps,flush=True)
