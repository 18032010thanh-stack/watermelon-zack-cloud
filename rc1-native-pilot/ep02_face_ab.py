# Face-only comparison against verified Lighting A artifact 16160950688.
# Do not change camera, poses, geometry, lighting, props or render settings.
import os, sys, pathlib, struct, zlib, hashlib
import numpy as np
root=pathlib.Path.cwd()
out=pathlib.Path(sys.argv[sys.argv.index("--")+1]).resolve()
out.mkdir(parents=True,exist_ok=True)
assert sys.argv[sys.argv.index("--")+2]=="B"
# B characters_and_faces.md: transparent 1024 PNG, eyes 40-45%, mouth 62-68%,
# simple readable features, tiny highlights, raised brows. One shock expression only.
n=1024
yy,xx=np.ogrid[:n,:n]
rgba=np.zeros((n,n,4),dtype=np.uint8)
def oval(cx,cy,rx,ry,color):
    mask=((xx-cx)/rx)**2+((yy-cy)/ry)**2<=1
    rgba[mask]=color
def poly(points,color):
    mask=np.zeros((n,n),dtype=bool)
    for (x1,y1),(x2,y2) in zip(points,points[1:]+points[:1]):
        if y1!=y2:
            mask^=((yy>=min(y1,y2))&(yy<max(y1,y2))&(xx<x1+(yy-y1)*(x2-x1)/(y2-y1)))
    rgba[mask]=color
ink=(24,20,25,255)
oval(390,435,35,57,ink);oval(634,435,35,57,ink)
oval(380,417,9,12,(255,255,255,255));oval(624,417,9,12,(255,255,255,255))
poly([(332,337),(398,306),(449,330),(439,348),(397,330),(340,355)],ink)
poly([(575,330),(626,306),(692,337),(684,355),(627,330),(585,348)],ink)
oval(512,666,60,68,ink)
oval(512,684,36,22,(168,74,80,255))
def chunk(k,d):
    return struct.pack(">I",len(d))+k+d+struct.pack(">I",zlib.crc32(k+d)&0xffffffff)
png=b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",n,n,8,6,0,0,0))+chunk(b"IDAT",zlib.compress(b"".join(b"\0"+row.tobytes() for row in rgba),9))+chunk(b"IEND",b"")
texture=out/"B_FACE_SHOCK.png"
texture.write_bytes(png)
source=(root/"rc1-native-pilot/ep02_lighting_ab.py").read_text()
def replace(old,new):
    global source
    assert source.count(old)==1, "source anchor drift: "+old[:70]
    source=source.replace(old,new,1)
replace('data["look"]="night" if variant=="A" else {"sun":{"energy":0.0}}','data["look"]="night"')
replace('    if variant=="B":\n        # B world_and_light.md','    if False:\n        # B world_and_light.md')
replace('bake=out/"sample_bake.json";','for f in frames: f["actors"]["red"]["face"]="ep02_b_shock"\nbake=out/"sample_bake.json";')
replace('code=author.read_text()','code=author.read_text()\nface_anchor=\'p = os.path.join(FACES, fname + ".png")\'\nrequire(code.count(face_anchor)==1,"face loader anchor drift")\ncode=code.replace(face_anchor,face_anchor+\'\\n        if fname=="ep02_b_shock": p=str(EP02_FACE_TEXTURE)\',1)')
replace('EP02_BIND=bind,EP02_PROPS=bind_props))','EP02_BIND=bind,EP02_PROPS=bind_props,EP02_FACE_TEXTURE=out/"B_FACE_SHOCK.png"))')
replace('scope="LIGHTING_AB_STILLS_ONLY_NOT_PRODUCTION"','scope="FACE_AB_STILLS_ONLY_NOT_PRODUCTION"')
old=next(line for line in source.splitlines() if line.startswith('(out/"COMPARISON_RECEIPT.json").write_text'))
replace(old,'(out/"COMPARISON_RECEIPT.json").write_text(json.dumps(dict(variant="B",baseline_artifact=16160950688,source_bake_sha256=sha(fixed),frames=payload["source_frames"],changed="Red face texture only",face_sha256=sha(out/"B_FACE_SHOCK.png"),lighting="author LOOKS[night]",camera="fixed R3",assets="identical except Red face texture",searches=0,scope="Blender texture adaptation of B face drawing guidelines, not Studio SurfaceGui"),indent=2))')
exec(compile(source,str(root/"rc1-native-pilot/ep02_lighting_ab.py"),"exec"),{"__name__":"__main__","__file__":str(root/"rc1-native-pilot/ep02_lighting_ab.py")})
