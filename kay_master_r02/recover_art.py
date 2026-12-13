"""Recover a single native art plate from the approved V5 render.
Only character-covered regions are replaced by measured, aligned neighboring
frames. The original EP01 chroma is used solely to identify character masks.
This is a camera-locked art recovery, not independent articulated machinery.
No source images or video are committed. Run on GitHub with pinned artifacts.
"""
import cv2, numpy as np, hashlib, json, sys, subprocess
from pathlib import Path
cv2.setNumThreads(2)
original=Path(sys.argv[1]);v5=Path(sys.argv[2]);out=Path(sys.argv[3]);out.mkdir(parents=True,exist_ok=True)
assert hashlib.file_digest(original.open("rb"),"sha256").hexdigest()=="91c43dfc69db9680bfb2d914bc3736bcb0b9b109f0fa9fa4c1046a54bd1f5239"
assert hashlib.file_digest(v5.open("rb"),"sha256").hexdigest()=="0d0722b65018e576857e01dd89df17b828f9693128956ed72c9f1725fc007096"
B=[244,665,1084,1500,1920];Y=[205,586,965,1342];H=[379,377,375,378]
BOXES=[(220,445,385,650),(600,935,710,1071),(535,1270,615,1490),(400,1680,495,1907)]
HUES=[40,174,108,22]
DONORS=[[(48,-82.82),(36,-169.24),(42,-126.03),(30,-211.56)],[(48,-71.98)],[(54,-5.41),(42,-10.82)],[(42,-89.1),(24,-135.0)]]
def frame(path,n):
    c=cv2.VideoCapture(str(path));c.set(cv2.CAP_PROP_POS_FRAMES,n);ok,a=c.read();c.release()
    assert ok and a.shape==(1920,1080,3)
    return a
def chroma(a,i,tight=False):
    h,s,v=cv2.split(cv2.cvtColor(a,cv2.COLOR_BGR2HSV))
    d=np.abs(h.astype(np.int16)-HUES[i]);d=np.minimum(d,180-d)
    return ((d<=(9 if tight else 12))&(s>=(95 if tight else 65))&(v>=(60 if tight else 38))).astype(np.uint8)
A=frame(original,60);V=frame(v5,60)
mask=np.zeros((1920,1080),np.uint8)
for i,(x0,y0,x1,y1) in enumerate(BOXES):
    m=chroma(A[B[i]:B[i+1]],i)*255
    roi=np.zeros_like(m);roi[max(0,y0-B[i]):min(len(m),y1-B[i]),x0:x1]=255
    m=cv2.bitwise_and(m,roi);m=cv2.dilate(m,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(9,9)))
    sc=H[i]/(B[i+1]-B[i]);w=round(1080*sc);x=(1080-w)//2
    mask[Y[i]:Y[i]+H[i],x:x+w]=cv2.resize(m,(w,H[i]),interpolation=cv2.INTER_NEAREST)
mask=cv2.dilate(mask,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(3,3)))
R=V.copy();provenance=[]
for i,(y,h) in enumerate(zip(Y,H)):
    target=V[y:y+h];m=mask[y:y+h]>0
    sc=h/(B[i+1]-B[i]);w=round(1080*sc);x=(1080-w)//2
    ring=(cv2.dilate(m.astype(np.uint8),np.ones((41,41),np.uint8))>0)&(~m)
    rem=m.copy();dst=R[y:y+h];used=[]
    for n,shift in DONORS[i]:
        src=frame(v5,n)[y:y+h];mm=chroma(frame(original,n)[B[i]:B[i+1]],i,True)
        mm[:60]=0
        mm=cv2.dilate(mm,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(17,17)))
        cm=np.zeros((h,1080),np.uint8);cm[:,x:x+w]=cv2.resize(mm,(w,h),interpolation=cv2.INTER_NEAREST)
        mat=np.array([[1,0,shift],[0,1,0]],np.float32)
        aligned=cv2.warpAffine(src,mat,(1080,h),flags=cv2.INTER_LINEAR)
        valid=cv2.warpAffine((1-cm)*255,mat,(1080,h),flags=cv2.INTER_NEAREST)>0
        valid&=(np.indices(valid.shape)[1]>=x)&(np.indices(valid.shape)[1]<x+w)
        rr=ring&valid
        d=np.clip(target.astype(np.float32)-aligned.astype(np.float32),-45,45)
        weight=cv2.GaussianBlur(rr.astype(np.float32),(0,0),12)
        correction=cv2.GaussianBlur(d*rr[:,:,None],(0,0),12)/np.maximum(weight[:,:,None],1e-5)
        candidate=np.clip(aligned.astype(np.float32)+correction,0,255).astype(np.uint8)
        take=rem&valid;dst[take]=candidate[take];rem[take]=False
        used.append({"frame":n,"shift_px":shift,"pixels":int(take.sum())})
    if rem.any():dst[rem]=cv2.inpaint(dst,rem.astype(np.uint8)*255,3,cv2.INPAINT_TELEA)[rem]
    provenance.append({"lane":i,"masked_pixels":int(m.sum()),"fallback_pixels":int(rem.sum()),"donors":used})
assert np.array_equal(R[mask==0],V[mask==0])
# Temporary analysis inputs only; no source image or video uploaded to git.
cv2.imwrite(str(out/"plate.png"),R);cv2.imwrite(str(out/"mask.png"),mask)
cv2.imwrite(str(out/"baseline.png"),V)
subprocess.run(["/tmp/region_bake","1080","1920","1",str(out),"60","1"],input=cv2.cvtColor(R,cv2.COLOR_BGR2RGB).tobytes(),check=True)
(out/"art_receipt.json").write_text(json.dumps({"source_frame":60,"preserved_unmasked_pixels":int((mask==0).sum()),"recovered_pixels":int((mask>0).sum()),"provenance":provenance,"method":"aligned neighbor pixels with boundary illumination correction; EP01 QMS2 region geometry, q=1","limitation":"camera locked static art plate; mechanical subparts not recovered"},indent=2))
