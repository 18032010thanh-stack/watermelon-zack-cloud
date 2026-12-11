"""R9 deterministic preflight; not visual approval."""
import math
from motion_fire import pose_at,LANES
import red_r9
assert sum(v is not None for v in red_r9.observations())==664
for f in range(2910):
    for lane in LANES:
        r=pose_at(lane,f/60.)
        assert r['frame']==f and r['camera']['width']>0,(lane,f)
        assert len(set(a['id'] for a in r['actors']))==len(r['actors']),(lane,f)
        for a in r['actors']:
            for xy in a['points'].values():assert all(math.isfinite(v) for v in xy),(lane,f,a['id'])
assert pose_at('obsession',685/60)['labels']['title']=='MANIA'
assert pose_at('obsession',2452/60)['labels']['title']=='OBSESSION'
assert not pose_at('obsession',1.)['props']['pile_first']['visible']
assert pose_at('obsession',13.)['props']['pile_first']['destruction']==1.
assert pose_at('obsession',35.)['props']['pile_second']['destruction']==0.
assert any(a['id']=='ignored_victim' for a in pose_at('obsession',15.)['actors'])
print('R9_PREFLIGHT_PASS: 11640 lane states; 664 retained head observations; discrete labels and independent obstacles.')
