"""Shared shadow-track adapter for private diagnostic preview only.
Retains author-baked pose/visibility; never approves a restore or production render.
Call plan() before creating rigs, bind() after author pose keyframes.
"""
import math, copy

def require(ok, message):
    if not ok:
        raise ValueError(message)

def plan(data):
    require(data["fps"] == 24, "unsupported fps")
    frames = data["frames"]
    require(bool(frames), "empty beat")
    sources = {}
    for kind in ("rc1_shadow_reference", "rc1_independent_shadow_candidates", "rc1_conditional_shadow_tracks"):
        block = data.get(kind)
        if not block:
            continue
        entries = {block["owner"]: block} if kind == "rc1_shadow_reference" else block
        for owner, entry in entries.items():
            require(owner not in sources, "duplicate owner: " + owner)
            sources[owner] = (kind, entry)
    result = {}
    used = set()
    missing = {}
    conditional = set()
    for i, frame in enumerate(frames, 1):
        for owner, cue in frame["rc1_effect_cues"]["shadows"].items():
            require(owner in data["actors"], "unknown owner")
            state = cue["state"]
            if state != "attached" and owner not in sources:
                missing.setdefault(owner, []).append(i)
            if "if_" in state or cue.get("visible") == "conditional":
                conditional.add(owner)
    for owner, (kind, entry) in sources.items():
        actor = entry["actor"]
        require(owner in data["actors"] and actor in data["actors"] and actor != owner and actor not in used, "invalid shadow identity")
        require(data["actors"][actor] == data["actors"][owner], "avatar mismatch")
        used.add(actor)
        if kind == "rc1_conditional_shadow_tracks":
            require(entry["default"] == "fallback", "automatic restoration prohibited")
            branches = entry["branches"]
            require(set(branches) == {"fallback", "restore_if_verified"}, "bad branches")
            for label, rows in branches.items():
                require(len(rows) == len(frames), "branch length mismatch")
                for row in rows:
                    check_scale(row["scale"])
                    check_pose(row["actor"])
            rows = branches["fallback"]
            require(all(f["actors"][actor] == r["actor"] for f, r in zip(frames, rows)), "fallback differs from bake")
            scales = [r["scale"] for r in rows]
        else:
            scales = entry["scale_by_frame"]
        require(len(scales) == len(frames), "scale length mismatch")
        for f, s in zip(frames, scales):
            check_scale(s)
            check_pose(f["actors"][actor])
        result[owner] = {"actor": actor, "scales": copy.deepcopy(scales),
                         "material": entry.get("material", "#08090e"),
                         "spec": entry.get("spec", 0.0),
                         "geometry_reviewed": False,
                         "visible_frames": sum(f["actors"][actor]["vis"] for f in frames)}
    return {"status": "DIAGNOSTIC_ONLY_NOT_RENDER_APPROVAL",
            "tracks": result, "missing": {k: len(v) for k,v in missing.items()},
            "conditional_owners": sorted(conditional)}

def check_scale(s):
    require(len(s) == 3 and all(math.isfinite(x) and x > 0 for x in s), "invalid scale")

def check_pose(p):
    require(len(p["loc"]) == 3 and all(math.isfinite(x) for x in p["loc"]), "invalid location")
    require(math.isfinite(p["yaw"]) and type(p["vis"]) is bool, "invalid pose")
    require(all(len(j) == 3 and all(math.isfinite(x) for x in j) for j in p["joints"].values()), "invalid joints")

def bind(rigs, data, bsets, *, diagnostic_only=False):
    require(diagnostic_only is True, "production binding unavailable")
    p = plan(data)
    require(not p["missing"], "unresolved owner tracks: " + repr(p["missing"]))
    for owner, track in p["tracks"].items():
        rig = rigs[track["actor"]]
        mat = bsets.mat("RC1_shadow_diag_" + owner, track["material"], rough=.95, spec=track["spec"])
        node = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        require(node.inputs["Emission Strength"].default_value == 0, "shadow emission")
        require(not any(n.type == "TEX_IMAGE" for n in mat.node_tree.nodes), "shadow texture")
        meshes = [o for o in rig["collection"].objects if o.type == "MESH"]
        require(bool(meshes), "no shadow meshes")
        for obj in meshes:
            require(len(obj.material_slots) > 0, "missing mesh material")
            for slot in obj.material_slots:
                slot.link = "OBJECT"
                slot.material = mat
        for i, s in enumerate(track["scales"], 1):
            rig["root"].scale = s
            rig["root"].keyframe_insert("scale", frame=i)
    return p
