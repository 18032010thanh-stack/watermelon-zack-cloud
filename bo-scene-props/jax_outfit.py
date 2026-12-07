"""Native R6 wardrobe adapter; no generated art, mesh replacements or asset uploads."""
import json
from pathlib import Path
import bpy
import rbx_import

TOPS=("Torso","Left Arm","Right Arm")
LEGS=("Left Leg","Right Leg")
DONORS=("jax","ben","kai","milo","theo","remy","pip")

def import_jax(avatar_root, name="Jax", shirt="jax"):
    root=Path(avatar_root)
    if shirt not in DONORS:raise ValueError("unreviewed shirt source: "+shirt)
    rig=rbx_import.import_avatar(str(root/"jax"),name)
    assert rig["type"]=="R6"
    base=rig["data"]["parts"]
    # Identical original R6 topology and UV maps, confirmed against the author JSON.
    for donor,parts in ((shirt,TOPS),("red",LEGS)):
        src=json.loads((root/donor/"avatar.json").read_text())
        assert src["rig"]=="R6"
        for part in parts:
            for field in ("verts","faces","uvs"):
                assert src["parts"][part][field]==base[part][field],(donor,part,field)
        mat=rbx_import.body_material(name+"_"+donor+"_wardrobe_"+parts[0],str(root/donor/"body.png"))
        for part in parts:
            rig["parts"][part].data.materials[0]=mat
    # Head, face and MeshPartAccessory (white hair) never replaced.
    return rig

def set_shirt(rig,avatar_root,shirt):
    if shirt not in DONORS:raise ValueError(shirt)
    p=Path(avatar_root)/shirt
    src=json.loads((p/"avatar.json").read_text())
    for name in TOPS:
        for field in ("verts","faces","uvs"):
            assert src["parts"][name][field]==rig["data"]["parts"][name][field]
    mat=rbx_import.body_material("Jax_top_"+shirt,str(p/"body.png"))
    for name in TOPS:rig["parts"][name].data.materials[0]=mat
    return mat
