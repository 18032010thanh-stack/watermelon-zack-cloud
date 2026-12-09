"""Verify the exact unmodified export and extract only its expected glTF."""
import sys,pathlib,zipfile,json,shutil
source,dest,out=map(pathlib.Path,sys.argv[1:])
with zipfile.ZipFile(source) as z:
    info=z.getinfo("Export.gltf")
    if info.file_size != 527387442: raise ValueError("Unexpected export length")
    if len(z.infolist()) != 1: raise ValueError("Unexpected archive layout")
    with z.open(info) as src,(dest/"Export.gltf").open("wb") as target: shutil.copyfileobj(src,target)
g=json.loads((dest/"Export.gltf").read_text())
keys=("nodes","meshes","materials","textures","images","buffers","scenes")
report={k:len(g.get(k,[])) for k in keys}
report["mesh_nodes"]=sum("mesh" in n for n in g["nodes"])
report["embedded_images"]=sum(i.get("uri","").startswith("data:") or "bufferView" in i for i in g["images"])
report["embedded_buffers"]=sum(b.get("uri","").startswith("data:") for b in g["buffers"])
report["base_color_textured_materials"]=sum("baseColorTexture" in m.get("pbrMetallicRoughness",{}) for m in g["materials"])
report["normal_mapped_materials"]=sum("normalTexture" in m for m in g["materials"])
report["status"]="SOURCE_VERIFIED"
if report["nodes"]!=20401 or report["mesh_nodes"]!=14022 or report["meshes"]!=4230 or report["images"]!=280: raise ValueError("Source structure mismatch")
if report["embedded_images"]!=report["images"] or report["embedded_buffers"]!=report["buffers"]: raise ValueError("External dependencies not present")
(out/"source-status.json").write_text(json.dumps(report,indent=2))
print(json.dumps(report))
