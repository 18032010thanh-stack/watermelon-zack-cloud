"""Contact fitting for the next pose revision. Reuse original reach(), never stretch bones.
This helper is staged, not wired into V2 jobs already running.
"""
import math
from itertools import product

def candidates():
    # forward distance, pelvis drop as fraction of measured hip height, spine lean
    for forward,drop,lean in product((0.,.06,.12,.18,.24),(.35,.50,.65,.75),(25.,40.,55.,65.)):
        yield forward,drop,lean

def rank(residuals, forward, drop, lean):
    if not residuals or any(not math.isfinite(r) or r<0 for r in residuals):
        return (math.inf,math.inf)
    # Accuracy first; prefer smaller corrections only once within 25 mm.
    error=max(residuals)
    return (max(0.,error-.025),forward+.15*drop+.002*lean)

def fit(H, arm, goals, base, yaw, frame, setup):
    """setup(loc, yaw, drop_m, lean_deg, frame) must reset full pose each time.
    goals: list of (side, actual wrist target, pole direction) in world coordinates.
    Return a measured candidate; no claim of finger contact or collision-free stance.
    """
    from mathutils import Vector
    fwd=Vector((math.sin(math.radians(yaw)),-math.cos(math.radians(yaw)),0))
    hip=H['RIG'][arm]['hip'].z
    if hip<=0 or not goals:raise ValueError('Invalid rig or contact goals')
    best=None
    def apply(c):
        forward,drop,lean=c
        setup(base+fwd*forward,yaw,drop*hip,lean,frame)
        for side,target,pole in goals:
            H['reach'](arm,side,target,pole)
        H['upd']()
        errors=[(H['wp'](arm,arm.pose.bones['lowerarm02.'+side].tail)-target).length for side,target,_ in goals]
        return errors
    for c in candidates():
        errors=apply(c);score=rank(errors,*c)
        if best is None or score<best[0]:best=(score,c)
    errors=apply(best[1])
    return {'forward_m':best[1][0],'drop_fraction':best[1][1],'lean_deg':best[1][2],
        'wrist_errors_m':errors,'wrist_gate_pass':all(e<=.025 for e in errors),
        'status':'WRIST_ONLY_FINGER_AND_COLLISION_REVIEW_PENDING'}
def self_test():
    assert len(list(candidates()))==80
    assert rank([.020],0,.5,25)<rank([.027],0,.35,25)
    assert rank([.020],0,.5,25)<rank([.020],.12,.5,25)
    assert rank([.01,.1],0,.5,25)[0]>.07
    assert math.isinf(rank([math.nan],0,.5,25)[0])
    print('5 contact-ranking checks PASS; Blender execution pending')
if __name__=='__main__':self_test()
