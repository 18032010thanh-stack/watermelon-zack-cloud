"""Reference-driven 2.5D geometry cache reader and offline quality measurements.

This stores actual rectangle mesh surfaces and their vertex/face colours, not
an image/video texture. The renderer uses this cache to construct triangles.
QMS2 rectangle regions are constant-colour; QMS1 interpolates four corners.
Pixel-space x,y has its origin at the upper left; every rectangle describes its
outer edges. A native orthographic render aligns pixel centres at x+.5,y+.5.
"""
from __future__ import annotations
import argparse,json,math,struct,zlib
from pathlib import Path
import numpy as np
from PIL import Image

def read_cache(path):
    raw=zlib.decompress(Path(path).read_bytes())
    magic,w,h,n,param=struct.unpack_from('<4sHHII',raw)
    if magic not in (b'QMS1',b'QMS2'):raise ValueError('Unknown mesh format')
    coord=np.frombuffer(raw,dtype='<u2',count=4*n,offset=16).reshape(4,n).T.copy()
    k=12 if magic==b'QMS1' else 3
    col=np.frombuffer(raw,dtype=np.uint8,count=k*n,offset=16+8*n).reshape(k,n).T.copy()
    if len(raw)!=16+(8+k)*n:raise ValueError('Geometry byte count mismatch')
    return {'format':magic.decode(),'width':w,'height':h,'count':n,'parameter':param,'rectangles':coord,'colors':col}

def rasterize(d):
    im=np.zeros((d['height'],d['width'],3),np.float32)
    coverage=np.zeros(im.shape[:2],np.uint8)
    for i,(x,y,w,h) in enumerate(d['rectangles']):
        x,y,w,h=map(int,(x,y,w,h));c=d['colors'][i].astype(np.float32)
        if d['format']=='QMS2':im[y:y+h,x:x+w]=c
        else:
            c=c.reshape(4,3);u=(np.arange(w)[None,:,None]+.5)/w;v=(np.arange(h)[:,None,None]+.5)/h
            a=(1-u)*c[0]+(u-v)*c[1]+v*c[2]
            b=(1-v)*c[0]+u*c[2]+(v-u)*c[3]
            im[y:y+h,x:x+w]=np.where(u>=v,a,b)
        coverage[y:y+h,x:x+w]+=1
    if not np.all(coverage==1):raise ValueError('Missing or overlapping geometry coverage')
    return np.rint(im).clip(0,255).astype(np.uint8)

def metrics(original,reconstructed):
    a=np.asarray(original,dtype=np.float64);b=np.asarray(reconstructed,dtype=np.float64)
    e=a-b;mse=np.mean(e*e)
    from scipy.ndimage import gaussian_filter
    # Standard luminance SSIM with sigma1.5, 11px neighbourhood, 8-bit constants.
    ay=np.einsum('ijk,k->ij',a,[.2126,.7152,.0722]);by=np.einsum('ijk,k->ij',b,[.2126,.7152,.0722])
    mu_a=gaussian_filter(ay,1.5,truncate=3.5);mu_b=gaussian_filter(by,1.5,truncate=3.5)
    va=gaussian_filter(ay*ay,1.5,truncate=3.5)-mu_a*mu_a
    vb=gaussian_filter(by*by,1.5,truncate=3.5)-mu_b*mu_b
    cov=gaussian_filter(ay*by,1.5,truncate=3.5)-mu_a*mu_b
    ssim=((2*mu_a*mu_b+6.5025)*(2*cov+58.5225))/((mu_a*mu_a+mu_b*mu_b+6.5025)*(va+vb+58.5225))
    return {'psnr_db':float(10*np.log10(255*255/mse)) if mse else float('inf'),'ssim_luminance':float(ssim[5:-5,5:-5].mean()),'max_abs_rgb_error':float(abs(e).max()),'mean_abs_rgb_error':float(abs(e).mean()),'mse':float(mse)}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('cache');p.add_argument('--reference');p.add_argument('--output');p.add_argument('--report');a=p.parse_args()
    d=read_cache(a.cache);im=rasterize(d)
    if a.output:Image.fromarray(im).save(a.output)
    out={k:v for k,v in d.items() if k not in ('rectangles','colors')};out['cache_bytes']=Path(a.cache).stat().st_size
    if a.reference:out.update(metrics(Image.open(a.reference).convert('RGB'),im))
    if a.report:Path(a.report).write_text(json.dumps(out,indent=2))
    print(json.dumps(out,indent=2))
