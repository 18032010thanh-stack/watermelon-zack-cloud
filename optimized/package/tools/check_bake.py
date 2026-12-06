"""Verify baked scene and render input on Blender; not visual approval."""
import bpy,sys,json
from pathlib import Path
voice,plan=sys.argv[sys.argv.index('--')+1:]
t=json.loads(Path(voice).read_text());p=json.loads(Path(plan).read_text())
s=bpy.context.scene
n=t['frame_count']
assert s.frame_start==1 and s.frame_end==n and s.render.fps==30 and s.render.fps_base==1
assert s.camera is not None
assert p['still_frames']==sorted(set(p['still_frames'])) and all(1<=x<=n for x in p['still_frames'])
assert len(p['still_frames'])==len(t['shots'])
for f,shot in zip(p['still_frames'],t['shots']):assert shot['frame_start']<=f<=shot['frame_end']
ranges=p['motion_ranges']
assert ranges and all(1<=a<b<=n for a,b in ranges), 'Supply motion intervals for critical actions'
for a,b in ranges:
    assert b-a+1>=2
print('BAKE STRUCTURE PASS; motion/contact/visual review required')
