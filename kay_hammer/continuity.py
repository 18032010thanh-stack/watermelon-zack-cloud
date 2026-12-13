"""Receipt-derived local continuity correction for R05. Only listed arm transition frames change.
Intervals are measured from R05 actual native animation, not inferred from a reference video."""
import json,math
from pathlib import Path
from mathutils import Vector
DATA=Path(__file__).with_name('continuity_intervals.json')
INTERVALS=json.loads(DATA.read_text()) if DATA.exists() else []
def apply(joints,lane,frame):
    for i,p,a,b,base,delta,m0,m1 in INTERVALS:
        if i!=lane or not a<frame<b:continue
        u=(frame-a)/(b-a);h=u*u*(3-2*u)
        c0=(u*u*u-2*u*u+u)*(b-a);c1=(u*u*u-u*u)*(b-a)
        angles=[base[k]+delta[k]*h+c0*m0[k]+c1*m1[k] for k in range(2)]
        shoulder=joints['torso'][1]
        elbow=shoulder+Vector((43*math.cos(angles[0]),43*math.sin(angles[0])))
        wrist=elbow+Vector((42*math.cos(angles[1]),42*math.sin(angles[1])))
        joints[p+'_arm']=(shoulder,elbow);joints[p+'_fore']=(elbow,wrist)
