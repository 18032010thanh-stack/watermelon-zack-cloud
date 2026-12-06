import sys, pathlib, json, subprocess, os
root=pathlib.Path(sys.argv[1]);part=int(sys.argv[2]);n=int(sys.argv[3])
frames=list(range(1,n+1,3));ids=frames[part::4]
if not ids:raise RuntimeError('empty shard')
(root/'frames').mkdir(exist_ok=True,parents=True)
subprocess.run(['/tmp/blender/blender','-b',str(root/'story-packed.blend'),'--python-exit-code','1','-P','rc/engine/zack-3d-short/scripts/render_frames.py','--',str(root/'frames'),'8','180',','.join(map(str,ids))],check=True)
for f in ids:assert (root/'frames'/f'k_{f:04d}.png').stat().st_size>0
print('rendered',len(ids),'frames',part)
