import json,sys,pathlib
out=pathlib.Path(sys.argv[1]).resolve()
items=json.loads((pathlib.Path(__file__).parent/"manifest.json").read_text())["external"][int(sys.argv[2]):int(sys.argv[3])]
for x in items:
    p=out/"downloads"/x["id"]/"model.gltf"
    x.update(file=str(p),source="https://polyhaven.com/a/"+x["id"],license="CC0",unit="metres (source import)")
    if not p.exists():x["error"]="Download unavailable"
(out/"prepared.json").write_text(json.dumps(items,indent=2))
