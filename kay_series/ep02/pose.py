"""Contact-aware angular pose transitions. Fixed bone lengths preserved."""
from core.rig import solve,blend_pose
from ep02.story import state,TRACKS
def pose_at(i,t):
    p=solve(state(i,t),i)
    for k in range(1,len(TRACKS[i])-1):
        q=TRACKS[i][k][0];before=TRACKS[i][k-1][3];after=TRACKS[i][k][3]
        if before==after:continue
        span=.18 if after!='exit' else .085
        if after=='swing':
            if q-span<=t<q:
                return blend_pose(solve(state(i,q-span),i),solve(state(i,q),i),(t-(q-span))/span)
            continue
        if before=='swing':
            if q<=t<q+span:
                return blend_pose(solve(state(i,q-1e-6),i),solve(state(i,q+span),i),(t-q)/span)
            continue
        if q-span<=t<q+span:
            return blend_pose(solve(state(i,q-span),i),solve(state(i,q+span),i),(t-(q-span))/(span*2))
    return p
