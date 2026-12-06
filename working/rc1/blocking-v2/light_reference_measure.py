"""Use original f466 skin highlight as an actual reference, not invented EV.
Manual ROIs are in the actual raw 360x640 benchmark and C035 540x960
withdrawal image. Calculate a conservative candidate from lit forearm
90th percentile only; don't chase the shirt's different orientation with EV.
"""
import sys,json,math
from pathlib import Path
from PIL import Image
import numpy as np
src,cur,out=map(Path,sys.argv[1:])
def measure(p,boxes):
    a=np.asarray(Image.open(p).convert('RGB'),dtype=float)/255.
    rows={}
    for name,box in boxes.items():
        x0,y0,x1,y1=box
        b=a[y0:y1,x0:x1]
        lin=np.where(b<=.04045,b/12.92,((b+.055)/1.055)**2.4)@np.array([.2126,.7152,.0722])
        rows[name]={'roi_xyxy':box,'median':float(np.quantile(lin,.5)),'p90':float(np.quantile(lin,.9))}
    return rows
a=measure(src,{'forearm':(53,355,95,392),'shirt':(170,378,285,455)})
b=measure(cur,{'forearm':(251,480,286,540),'shirt':(104,395,215,482)})
# Display-referred linearized sRGB, not scene radiance. Only a test candidate.
d=math.log2(a['forearm']['p90']/b['forearm']['p90'])
result={'reference':a,'current':b,'exposure_candidate_delta_ev':d,'method':'log2 ratio of linearized sRGB luminance P90 in visually selected skin ROIs; approximate exposure candidate, not exact author setting; shirt contrast also depends on geometry and light direction'}
out.write_text(json.dumps(result,indent=2))
print(d)
