"""Shared deterministic, clipped planar geometry for Kay series."""
import math
from collections import defaultdict
W,H=1080,1920
HEADER,BOTTOM,GAP=205,200,2
# V5 approved layout, same aspect-preserving margins and relative heights.
LANE_HEIGHTS=(379,377,375,378)
assert sum(LANE_HEIGHTS)+3*GAP==H-HEADER-BOTTOM
PALETTE=('#FFFFFF','#DA1452','#3F7FE9','#F6C93A')
NAMES=('MADNESS','OBSESSION','DISCIPLINE','MOTIVATION')
def clamp(x,a=0,b=1): return min(b,max(a,x))
def mix(a,b,t):
    a=a.lstrip('#');b=b.lstrip('#');t=clamp(t)
    return '#'+''.join(f'{round(int(a[i:i+2],16)*(1-t)+int(b[i:i+2],16)*t):02x}' for i in (0,2,4))
def rgb(c):
    c=c.lstrip('#');return tuple(int(c[i:i+2],16)/255 for i in (0,2,4))+(1,)
def smooth(u):
    u=clamp(u);return u*u*(3-2*u)
def clip_poly(p,box):
    if not box:return p
    x0,y0,x1,y1=box
    for axis,k,sgn in ((0,x0,1),(0,x1,-1),(1,y0,1),(1,y1,-1)):
        if not p:return []
        out=[];a=p[-1];ina=sgn*(a[axis]-k)>=0
        for b in p:
            inb=sgn*(b[axis]-k)>=0
            if ina!=inb:
                u=(k-a[axis])/(b[axis]-a[axis])
                out.append((a[0]+u*(b[0]-a[0]),a[1]+u*(b[1]-a[1])))
            if inb:out.append(b)
            a,ina=b,inb
        p=out
    return p
def capsule_pts(a,b,w,n=8):
    x,y=a;X,Y=b;ang=math.atan2(Y-y,X-x);r=w/2
    return [(X+r*math.cos(ang-math.pi/2+math.pi*j/n),Y+r*math.sin(ang-math.pi/2+math.pi*j/n)) for j in range(n+1)]+[(x+r*math.cos(ang+math.pi/2+math.pi*j/n),y+r*math.sin(ang+math.pi/2+math.pi*j/n)) for j in range(n+1)]
class Batch:
    def __init__(self):
        self.data=defaultdict(lambda:[[],[]]);self.z=0;self.shapes=0;self.fade=0;self.fades={}
    def poly(self,pts,c,box=None):
        if len(pts)<3:return
        if box and (max(p[0] for p in pts)<box[0] or min(p[0] for p in pts)>box[2] or max(p[1] for p in pts)<box[1] or min(p[1] for p in pts)>box[3]):return
        pts=clip_poly(pts,box)
        if len(pts)<3:return
        # Eliminate duplicate consecutive boundary vertices.
        clean=[]
        for p in pts:
            if not clean or abs(p[0]-clean[-1][0])+abs(p[1]-clean[-1][1])>1e-5:clean.append(p)
        if len(clean)>2 and abs(clean[0][0]-clean[-1][0])+abs(clean[0][1]-clean[-1][1])<1e-5:clean.pop()
        if len(clean)<3:return
        self.z+=.003;self.shapes+=1
        if self.fade:
            k=(c,self.fade)
            if k not in self.fades:self.fades[k]=mix(c,'#080A0D',self.fade)
            c=self.fades[k]
        vs,fs=self.data[c];i=len(vs)
        vs.extend((x,H-y,self.z) for x,y in clean);fs.append(tuple(range(i,i+len(clean))))
    def rect(self,x,y,w,h,c,box=None):
        if w>0 and h>0:self.poly([(x,y),(x+w,y),(x+w,y+h),(x,y+h)],c,box)
    def line(self,a,b,w,c,box=None):
        self.poly(capsule_pts(a,b,w),c,box)
    def disk(self,x,y,r,c,box=None,n=24):
        self.poly([(x+r*math.cos(2*math.pi*j/n),y+r*math.sin(2*math.pi*j/n)) for j in range(n)],c,box)
class Lane:
    def __init__(self,b,i,cam_x,cam_y,scale):
        self.b=b;self.i=i;self.top=HEADER+sum(LANE_HEIGHTS[:i])+i*GAP
        self.height=LANE_HEIGHTS[i];self.margin=54
        self.box=(self.margin,self.top+48,W-self.margin,self.top+self.height)
        self.scale=scale;self.cam_x=cam_x;self.cam_y=cam_y;self.floor=self.top+self.height-52
    def xy(self,p):return (self.margin+(p[0]-self.cam_x)*self.scale,self.floor-(p[1]-self.cam_y)*self.scale)
    def poly(self,p,c):self.b.poly([self.xy(q) for q in p],c,self.box)
    def rect(self,x,y,w,h,c):self.poly([(x,y),(x+w,y),(x+w,y+h),(x,y+h)],c)
    def line(self,a,b,w,c):self.b.line(self.xy(a),self.xy(b),w*self.scale,c,self.box)
    def disk(self,x,y,r,c,n=24):
        X,Y=self.xy((x,y));self.b.disk(X,Y,r*self.scale,c,self.box,n)
    def box_outline(self,x,y,w,h,c,edge='#0C1016',th=3):
        self.rect(x,y,w,h,edge);self.rect(x+th,y+th,w-2*th,h-2*th,c)
    def visible(self,x,w=0):
        return x+w>=self.cam_x-80 and x<=self.cam_x+972/self.scale+80
