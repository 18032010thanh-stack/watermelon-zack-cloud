"""Direction C / original planar vector artwork. No reference images are read.
Pillow is used only to precompose original analytic shapes and masks; the
original QMS2 region baker converts this canvas to colored mesh geometry.
Final PNGs are rendered by Blender Workbench on GitHub.
"""
import math, random
from functools import lru_cache
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
W,H=720,1280
GROUND=864
S=1
NAVY=(7,10,24); WHITE=(242,244,247); AMBER=(240,181,77)
RED=(229,76,78); GREEN=(92,222,162)
def sat(x):return max(0,min(1,x))
def smooth(x):x=sat(x);return x*x*(3-2*x)
def ease(x):x=sat(x);return 1-(1-x)**3
def mix(a,b,q):return tuple(round(x+(y-x)*q) for x,y in zip(a,b))
def xy(v):
    return tuple(round(float(x)*S) for x in v)
def coords(v):
    if len(v) and isinstance(v[0],(tuple,list,np.ndarray)):
        return [xy(x) for x in v]
    return xy(v)
class ScaledDraw:
    def __init__(self,im):self.raw=ImageDraw.Draw(im)
    def line(self,points,fill=None,width=1,joint=None):
        self.raw.line(coords(points),fill=fill,width=max(1,round(width*S)),joint=joint)
    def rectangle(self,box,fill=None,outline=None,width=1):
        self.raw.rectangle(xy(box),fill=fill,outline=outline,width=max(1,round(width*S)))
    def rounded_rectangle(self,box,radius=0,fill=None,outline=None,width=1):
        self.raw.rounded_rectangle(xy(box),radius=round(radius*S),fill=fill,outline=outline,width=max(1,round(width*S)))
    def ellipse(self,box,fill=None,outline=None,width=1):
        self.raw.ellipse(xy(box),fill=fill,outline=outline,width=max(1,round(width*S)))
    def polygon(self,points,fill=None,outline=None):
        self.raw.polygon(coords(points),fill=fill,outline=outline)
    def point(self,point,fill=None):
        x,y=point;self.raw.rectangle(xy((x,y,x+.6,y+.6)),fill=fill)
    def text(self,point,*args,**kwargs):self.raw.text(xy(point),*args,**kwargs)
def D(im):return ScaledDraw(im)
def new(mode,size,color=None):
    return Image.new(mode,xy(size),color)
def font(size,bold=True):
    name="DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/"+name,max(8,int(size*S)))
def txt(d,x,y,s,size,color=WHITE,anchor="mm",bold=True):
    d.text((x,y),s,font=font(size,bold),fill=color,anchor=anchor,stroke_width=0)
def capsule(d,a,b,w,c):
    d.line([a,b],fill=c,width=max(1,round(w)))
    r=w/2
    for x,y in (a,b):d.ellipse((x-r,y-r,x+r,y+r),fill=c)
def poly(d,pts,fill):d.polygon(pts,fill=fill)
@lru_cache(maxsize=1)
def sky():
    rows=np.zeros((H*S,W*S,3),np.uint8)
    for y in range(H*S):
        q=sat(y/(GROUND*S))
        c=mix(NAVY,(56,43,70),q**2.0)
        rows[y,:,:]=c
    im=Image.fromarray(rows)
    d=D(im);rnd=random.Random(937)
    for i in range(95):
        x=rnd.randint(0,W-1);y=rnd.randint(30,590)
        c=mix((16,19,33),(82,86,108),rnd.random()**4)
        d.point((x,y),fill=c)
    glow=new("RGBA",(W,H));g=D(glow)
    mx,my=552,391
    g.ellipse((mx-39,my-39,mx+39,my+39),fill=(170,178,210,27))
    im=Image.alpha_composite(im.convert("RGBA"),glow.filter(ImageFilter.GaussianBlur(13*S)))
    d=D(im)
    d.ellipse((mx-22,my-22,mx+22,my+22),fill=(190,191,187,255))
    # Procedural crater markings clipped to disk.
    moon=new("RGBA",(44,44));md=D(moon);md.ellipse((0,0,43,43),fill=(204,204,193,255))
    for i in range(32):
        x=rnd.randrange(4,40);y=rnd.randrange(4,40);r=rnd.randrange(2,8)
        if (x-22)**2+(y-22)**2<(19-r)**2:md.ellipse((x-r,y-r,x+r,y+r),fill=(155+r*3,159+r*3,158+r*3,130))
    im.alpha_composite(moon,xy((mx-22,my-22)));return im
@lru_cache(maxsize=1)
def skyline():
    im=new("RGBA",(W,H));d=D(im);rnd=random.Random(110)
    # Layered shore; distant buildings are narrow and do not compete with rocket.
    for layer in range(3):
        base=740+layer*20
        x=-8
        while x<W+15:
            bw=rnd.randint(8,26);bh=rnd.randint(28,125)+round(21*math.sin(x*.013))
            bh=max(19,bh);top=base-bh
            color=mix((27,27,45),(13,17,28),layer/2)
            d.rectangle((x,top,x+bw,base),fill=(*color,255))
            if rnd.random()<.22:d.line((x+bw*.65,top,x+bw*.65,top-rnd.randint(4,19)),fill=(*color,255),width=1)
            for yy in range(top+6,base-4,7):
                for xx in range(x+3,x+bw-2,5):
                    if rnd.random()<(.21+.04*layer):
                        cc=rnd.choice([(73,66,64),(91,80,58),(46,53,72),(53,58,74)])
                        d.rectangle((xx,yy,xx+1,yy+2),fill=(*cc,230))
            x+=bw+rnd.randint(1,4)
    d.rectangle((0,780,W,GROUND),fill=(18,21,32,255))
    for yy in (783,804,833,861):d.line((0,yy,W,yy),fill=(35,37,50,255),width=1)
    for x in [22,76,641,697]:
        d.line((x,GROUND,x,750),fill=(68,70,85,255),width=2)
        d.rounded_rectangle((x-9,749,x+9,756),radius=2,fill=(95,99,112,255))
        for j in (-5,0,5):d.rectangle((x+j-1,751,x+j+1,754),fill=(226,225,205,255))
    for i in range(17):
        x=rnd.randrange(W);y=rnd.randrange(789,851)
        d.ellipse((x-1,y-1,x+1,y+1),fill=(144,104,51,255))
    return im
@lru_cache(maxsize=1)
def base_world():
    im=sky().copy();im.alpha_composite(skyline())
    a=np.asarray(im).copy()
    for y in range(GROUND*S,H*S):
        q=(y-GROUND*S)/((H-GROUND)*S)
        a[y,:,:3]=mix((22,24,37),(6,8,16),q);a[y,:,3]=255
    im=Image.fromarray(a)
    d=D(im);d.line((0,GROUND,W,GROUND),fill=(72,74,90,255),width=2)
    yy=np.arange(H*S,dtype=np.float32)[:,None]/S
    haze=np.exp(-((yy-760)/52)**2)*30
    ar=np.zeros((H*S,W*S,4),dtype=np.uint8)
    ar[:,:,:3]=(104,111,145);ar[:,:,3]=np.broadcast_to(haze,(H*S,W*S)).astype(np.uint8)
    im.alpha_composite(Image.fromarray(ar,"RGBA"))
    lm=layer();ld=D(lm)
    for x in (22,76,641,697):
        ld.polygon([(x-7,754),(x+7,754),(x+40,GROUND),(x-40,GROUND)],fill=(153,168,199,30))
        ld.ellipse((x-12,746,x+12,763),fill=(207,218,234,100))
        ld.ellipse((x-12,GROUND+7,x+12,GROUND+83),fill=(130,150,184,28))
    for x in (96,147,493,535):
        ld.ellipse((x-22,GROUND-8,x+22,GROUND+17),fill=(236,155,53,29))
    im.alpha_composite(lm.filter(ImageFilter.GaussianBlur(6*S)))
    d=D(im)
    for y in (GROUND+109,GROUND+235,GROUND+380):d.line((0,y,W,y),fill=(12,15,24,255),width=1)
    # Longer soft floor sheen under each worklight, matching the original mood.
    shine=layer();sd=D(shine)
    for x in (22,76,641,697):
        sd.ellipse((x-13,GROUND+9,x+13,GROUND+136),fill=(121,141,179,29))
    im.alpha_composite(shine.filter(ImageFilter.GaussianBlur(8*S)))
    return im
def layer():return new("RGBA",(W,H))
def reflect(im,objects,gain=.56):
    arr=np.asarray(objects).copy();out=np.zeros_like(arr)
    g=GROUND*S;n=min(g,H*S-g)
    out[g:g+n]=arr[g-n:g][::-1]
    fade=np.linspace(gain,.035,n)**1.15
    out[g:g+n,:,3]=(out[g:g+n,:,3]*fade[:,None]).astype(np.uint8)
    refl=Image.fromarray(out)
    im.alpha_composite(refl.filter(ImageFilter.GaussianBlur(.6*S)))
def tower(d,x=184,top=329,bottom=GROUND-7):
    l=x-41;r=x+41; steel=(103,108,125,255);dim=(48,54,72,255);hi=(153,157,167,255)
    for xx in (l-5,l,r,r+5):
        d.line((xx,top,xx,bottom),fill=dim if xx in (l-5,r+5) else steel,width=2)
    y=top
    while y<bottom-4:
        z=min(y+71,bottom)
        d.line((l,y,r,z),fill=steel,width=2);d.line((r,y,l,z),fill=dim,width=2)
        d.line((l,y,r,y),fill=hi,width=2);d.line((l,z,r,z),fill=steel,width=2)
        for xx in (l,r):d.ellipse((xx-2,y-2,xx+2,y+2),fill=hi)
        y=z
    for y in (top+114,top+258,bottom-79):
        d.rectangle((l-17,y,r+17,y+6),fill=(133,106,54,255))
        d.line((l-17,y-28,l-17,y),fill=steel,width=2);d.line((r+17,y-28,r+17,y),fill=steel,width=2);d.line((l-17,y-28,r+17,y-28),fill=steel,width=2)
        for xx in range(l-17,r+18,13):d.line((xx,y-28,xx,y),fill=dim,width=1)
    d.line((x,top-35,x,top+12),fill=AMBER,width=3)
    d.ellipse((x-3,top-40,x+3,top-34),fill=(255,204,108,255))
    # A narrow access ladder, cable, retracting arm and counterweight.
    for xx in (l+10,l+24):d.line((xx,top+12,xx,bottom-5),fill=(134,138,152,255),width=1)
    for y in range(top+15,bottom,13):d.line((l+10,y,l+24,y),fill=(108,113,129,255),width=1)
    d.line((r+6,top+72,340,top+72),fill=steel,width=3)
    d.line((r+6,top+72,304,top+119),fill=dim,width=2)
    d.line((339,top+72,339,top+130),fill=steel,width=1)
    d.rectangle((335,top+130,343,top+139),fill=AMBER)
    d.rectangle((l-12,bottom-4,r+12,bottom+7),fill=(73,76,91,255))
    for xx in (l+4,r-4):d.line((xx,top+3,xx,bottom),fill=(140,145,159,255),width=1)
    for y in range(top+24,bottom-15,71):
        d.line((l,y,r,y),fill=(72,77,95,255),width=1)
        d.line((l,y+2,r,y+2),fill=(27,32,48,255),width=1)
    for y in (top+114,top+258,bottom-79):
        for xx in range(l-17,r+13,13):poly(d,[(xx,y),(xx+5,y),(xx+2,y+6),(xx-3,y+6)],(55,49,40,255))
    d.line((r+5,top+8,r+12,top+23,r+12,bottom-20),fill=(52,57,72,255),width=2)
def equipment(d):
    d.rounded_rectangle((97,820,148,859),radius=3,fill=(61,66,79,255),outline=(110,116,128,255),width=1)
    d.rectangle((103,824,139,836),fill=(35,40,52,255))
    for i in range(3):d.ellipse((107+i*10,829,110+i*10,832),fill=AMBER if i==0 else (90,155,136,255))
    d.rectangle((120,843,145,858),fill=(145,80,48,255));d.rectangle((123,841,142,845),fill=(186,131,73,255))
    d.rounded_rectangle((495,820,536,859),radius=2,fill=(73,77,87,255),outline=(116,120,130,255))
    d.rectangle((501,825,529,835),fill=(23,37,46,255));d.line((506,832,512,828,517,832,523,827),fill=(105,200,167,255),width=1)
    d.line((507,859,507,864),fill=(35,39,48,255),width=3);d.line((529,859,529,864),fill=(35,39,48,255),width=3)
    d.rectangle((247,855,468,864),fill=(54,57,69,255))
    for x in range(247,461,19):poly(d,[(x,855),(x+9,855),(x+4,864),(x-5,864)],(203,157,61,255))
    d.line((250,851,467,851),fill=(106,111,126,255),width=2)
    for x,y,w,h in [(74,841,23,19),(152,831,30,28),(198,844,25,15),(544,843,29,16),(580,839,20,20)]:
        d.rounded_rectangle((x,y,x+w,y+h),radius=2,fill=(63,66,78,255),outline=(104,108,121,255),width=1)
        d.rectangle((x+3,y+3,x+w-3,y+6),fill=(133,95,47,255))
        d.line((x+4,y+8,x+4,y+h-3),fill=(38,43,57,255),width=1)
    d.line([(143,858),(155,863),(205,863),(217,857),(257,857)],fill=(40,45,57,255),width=2)
    d.line([(528,857),(543,863),(576,863),(590,858)],fill=(72,75,89,255),width=1)
    for x in (153,548):d.ellipse((x,849,x+3,852),fill=(255,189,78,255))
    for x in (247,468):d.rectangle((x-5,844,x+5,856),fill=(73,75,89,255))
def person(d,x,y,scale=1,pose="watch",phase=0,mirror=1,action=1):
    # World-space feet are planted. All joints are continuous 2D geometry.
    s=scale;w=3.1*s
    action=smooth(action)
    def p(a,b):return (x+a*s*mirror,y-b*s)
    bob=.8*math.sin(phase)
    hip=p(0,34);chest=p(0,58+bob);neck=p(0,65+bob)
    head=p(-1 if pose=="sad" else 0,76+bob)
    if pose=="sad":chest=p(-5,54);neck=p(-8,59);head=p(-11,69)
    if pose=="work":chest=p(7*action,58-5*action);neck=p(12*action,65-4*action);head=p(13*action,76-5*action)
    if pose=="cheer":chest=p(0,58+2*action*math.sin(phase));neck=p(0,65+2*action*math.sin(phase));head=p(0,76+2*action*math.sin(phase))
    capsule(d,hip,neck,w,WHITE)
    for sg in (-1,1):
        knee=p(sg*10,18);foot=p(sg*12,2)
        capsule(d,hip,knee,w*.88,WHITE);capsule(d,knee,foot,w*.80,WHITE)
        capsule(d,foot,p(sg*12+5*mirror,2),w*.72,WHITE)
    for sg in (-1,1):
        shoulder=p(sg*3,58 if pose!="sad" else 53)
        if pose=="cheer":elbow=p(sg*(13+6*action),47+25*action);hand=p(sg*(19+10*action),34+(51+3*math.sin(phase+sg))*action)
        elif pose=="work":elbow=p(sg*11+9*action,47-3*action);hand=p(sg*8+22*action,36+(11+3*math.sin(phase+sg))*action)
        elif pose=="sad":elbow=p(sg*10-5,40);hand=p(sg*8-4,24)
        else:elbow=p(sg*13,47);hand=p(sg*19,42+(10+3*math.sin(phase) if sg==1 else -11))
        capsule(d,shoulder,elbow,w*.83,WHITE);capsule(d,elbow,hand,w*.72,WHITE)
    rr=7.8*s;d.ellipse((head[0]-rr,head[1]-rr,head[0]+rr,head[1]+rr),fill=WHITE)
@lru_cache(maxsize=24)
def rocket_sprite(part,number):
    # Stylized Falcon 1, same family across all four attempts. 2D shading.
    h={"full":385,"upper":126,"lower":261}[part];w=52
    im=new("RGBA",(w+8,h+12));d=D(im);cx=(w+8)/2
    top=5;bottom=h+4;left=9;right=w-1
    shape=new("L",(w+8,h+12));sd=D(shape)
    if part in ("full","upper"):
        pts=[(left,bottom),(left,top+40),(left+3,top+24),(cx-7,top+7),(cx,top),(cx+7,top+7),(right-3,top+24),(right,top+40),(right,bottom)]
    else:pts=[(left,top),(right,top),(right,bottom),(left,bottom)]
    sd.polygon(pts,fill=255)
    col=new("RGBA",(w+8,h+12));cd=D(col)
    stops=[(0,(101,110,126)),(.14,(170,178,190)),(.38,(247,248,248)),(.57,(220,224,230)),(.82,(173,183,197)),(1,(85,94,111))]
    for xx in range(left,right+1):
        u=(xx-left)/(right-left)
        for (a,c),(b,e) in zip(stops,stops[1:]):
            if a<=u<=b:cc=mix(c,e,(u-a)/(b-a));break
        cd.line((xx,0,xx,h+11),fill=(*cc,255),width=1)
    im.paste(col,(0,0),shape);d=D(im)
    if part=="full":
        for y in (top+115,top+119,top+315):
            d.rectangle((left,y,right,y+3),fill=(71,76,89,255))
        d.rectangle((left,top+122,right,top+132),fill=(39,44,56,255))
        d.rectangle((left+1,top+139,right-1,top+141),fill=(151,59,54,255))
        txt(d,cx,top+184,"FALCON",8,(42,49,61,255));txt(d,cx,top+196,"1",12,(42,49,61,255))
        txt(d,cx,top+247,f"{number:02d}",17,(35,41,53,255))
    if part=="upper":
        d.rectangle((left,bottom-15,right,bottom-8),fill=(42,47,58,255))
    if part in ("full","lower"):
        d.rectangle((left,bottom-22,right,bottom),fill=(65,71,83,255))
        poly(d,[(cx-9,bottom),(cx+9,bottom),(cx+13,bottom+7),(cx-13,bottom+7)],(36,42,55,255))
    return im
def paste_rocket(im,x,base_y,scale=1,angle=0,number=1,part="full"):
    s=rocket_sprite(part,number)
    s=s.resize((max(1,round(s.width*scale)),max(1,round(s.height*scale))),Image.Resampling.LANCZOS)
    # rotate about center, preserving world base point analytically.
    dy=(s.height/(2*S)-5*scale)
    cx=x+math.sin(angle)*dy;cy=base_y-math.cos(angle)*dy
    if abs(angle)>.001:s=s.rotate(-math.degrees(angle),resample=Image.Resampling.BICUBIC,expand=True)
    im.alpha_composite(s,(round(cx*S-s.width/2),round(cy*S-s.height/2)))
def exhaust(im,x,y,angle,t,strength=1,scale=1,floor=None):
    d=D(im);length=(65+11*math.sin(t*26)+5*math.sin(t*53))*strength*scale;wid=13*scale*strength
    def p(a,b):return (x+a*math.cos(angle)-b*math.sin(angle),y+a*math.sin(angle)+b*math.cos(angle))
    def emit(points,col):
        if floor is not None:
            # Clip the flame polygon to the launch slab. The mirror is rendered separately.
            clipped=[]
            for a,b in zip(points,points[1:]+points[:1]):
                ai=a[1]<=floor;bi=b[1]<=floor
                if ai:clipped.append(a)
                if ai!=bi:
                    q=(floor-a[1])/(b[1]-a[1])
                    clipped.append((a[0]+q*(b[0]-a[0]),floor))
            points=clipped
        if len(points)>=3:poly(d,points,col)
    emit([p(-wid,0),p(-wid*.68,length*.46),p(0,length),p(wid*.68,length*.46),p(wid,0)],(242,104,26,225))
    emit([p(-wid*.60,0),p(-wid*.29,length*.56),p(0,length*.83),p(wid*.29,length*.56),p(wid*.60,0)],(255,194,65,255))
    emit([p(-wid*.28,0),p(0,length*.62),p(wid*.28,0)],(255,250,212,255))
def soft_clouds(im,points,blur=6):
    cloud=layer();d=D(cloud)
    for x,y,rx,ry,alpha in points:
        if rx<1 or ry<1:continue
        d.ellipse((x-rx,y-ry,x+rx,y+ry),fill=(187,190,201,int(max(0,min(220,alpha)))))
    im.alpha_composite(cloud.filter(ImageFilter.GaussianBlur(blur*S)))
def glow(im,x,y,r,alpha=65,color=(255,157,52)):
    g=layer();d=D(g);d.ellipse((x-r,y-r,x+r,y+r),fill=(*color,int(alpha)))
    im.alpha_composite(g.filter(ImageFilter.GaussianBlur(r*.55*S)))
def hud(im,f,title,sub,failed,success=False,active=0,hook=False,end=False):
    d=D(im);center=340
    # Compact original mark, not a channel name or official company branding.
    d.rounded_rectangle((56,148,211,187),radius=3,fill=(10,13,24,225),outline=(75,78,97,255))
    txt(d,66,167,"4TH",19,WHITE,"lm")
    txt(d,112,167,"ATTEMPT",13,AMBER,"lm")
    txt(d,center,205,"ELON MUSK  /  SPACEX",17,(175,183,202),bold=False)
    size=min(34,int(550/max(1,len(title))/.58))
    txt(d,center,241,title,size,WHITE)
    d.line((105,266,575,266),fill=(81,85,104,255),width=1)
    txt(d,center,285,sub,17,(202,209,223),bold=False)
    for j in range(4):
        x=244+j*59;y=310
        c=RED if j<failed else GREEN if success and j==3 else AMBER if active==j+1 else (88,96,115)
        d.rounded_rectangle((x,y,x+46,y+40),radius=4,fill=(14,18,29,242),outline=(*c,255),width=2)
        if j<failed:
            d.line((x+16,y+12,x+30,y+28),fill=c,width=3);d.line((x+30,y+12,x+16,y+28),fill=c,width=3)
        elif success and j==3:
            d.line((x+11,y+21,x+20,y+29,x+35,y+12),fill=c,width=3,joint="curve")
        else:txt(d,x+23,y+20,f"{j+1:02d}",17,c)
    # Ground action stays clean; no low caption behind Shorts UI.
    if end:txt(d,340,993,"2006  —  2008",17,(181,190,207))
def shift_camera(im,shift):
    # When tracking upward, move the entire planar world down as one layer.
    # The revealed top uses the same night gradient; no rectangular inset.
    offset=round(max(0,shift)*S)
    if offset==0:return im
    out=new("RGBA",(W,H),(*NAVY,255))
    out.alpha_composite(im,(0,offset))
    return out
def crop_camera(im,zoom=1,panx=0,pany=0):
    # camera is an affine viewport; no 3D transforms.
    if zoom==1 and abs(panx)<.001 and abs(pany)<.001:return im
    # Zoom-out uses a flat background, never stretches the graphic.
    out=sky().copy()
    if zoom>=1:
        sw=W/zoom;sh=H/zoom;cx=W/2+panx;cy=H/2+pany
        l=max(0,min(W-sw,cx-sw/2));top=max(0,min(H-sh,cy-sh/2))
        return im.crop(xy((l,top,l+sw,top+sh))).resize((W*S,H*S),Image.Resampling.BICUBIC)
    s=im.resize((round(W*S*zoom),round(H*S*zoom)),Image.Resampling.LANCZOS)
    out.alpha_composite(s,(round((W*S-s.width)/2-panx*S),round((H*S-s.height)/2-pany*S)))
    return out
def history_nozzle(f,n):
    # Trail samples are evaluated at the earlier animation time, not a straight
    # arbitrary line from the current rocket to the pad.
    start={1:118,2:339,3:561,4:882}[n]
    e=max(0,(f-start)/30)
    if n==1:
        if f<228:
            q=sat(e/3.67);return 357+45*q*q,854-345*ease(q),1,True
        v=(f-228)/110;k=sat(v/.66)
        return 402+111*k,854-345*(1-k*k),1-.67*smooth(k),v<.66*.47
    if n==2:
        if f<450:
            q=sat(e/3.7);return 357+30*q*q,854-550*ease(q),1-.33*smooth(q),True
        v=(f-450)/111
        rs=max(.32,.67-.3*v)
        return 387+50*v,854-550-40*math.sin(v*4)-261*rs,rs,v<.18
    if n==3:
        if f>=671:return 377,294,.60,False
        q=sat(e/3.67);return 357+20*q*q,854-560*ease(q),1-.4*smooth(q),True
    q=sat(e/(233/30))
    return 357+16*q,854-620*smooth(q),1-.55*smooth(q),True
def trail_layer(f,n):
    start={1:118,2:339,3:561,4:882}[n]
    t=(f-start)/30;fx=layer()
    if t<0:return fx
    points=[]
    # 0.067s emission steps, with soft-edged white and blue-gray vapor.
    for old in range(max(start,f-(250 if n==4 else 180)),f+1,2):
        x,y,s,on=history_nozzle(old,n)
        if not on:continue
        age=(f-old)/30
        fade=max(.20 if n==4 else 0,1-age/(10.5 if n==4 else 6.3))
        x+=math.sin(old*.17+age*.8)*min(9,age*2.3)
        rad=(4+min(17,age*4.4))*max(.60,s)
        points.append((x,y+5+min(18,age*3),rad,rad*1.9,(205 if n==4 else 176)*fade))
    # Ground cloud expands even after thrust stops, then dissipates.
    q=sat(t/1.8);fade=max(.20 if n==4 else 0,1-max(0,t-2.4)/6.8)
    rnd=random.Random(n*127)
    for i in range(30):
        aa=rnd.random()*math.tau;rr=(rnd.random()**.65)*(15+105*q)
        points.append((357+math.cos(aa)*rr,GROUND-13-rnd.random()*31*q,12+17*q,5+8*q,(45+75*q)*fade))
    soft_clouds(fx,points,4.5)
    if n==4:
        # Denser irregular white plume core and a soft, broad cloud under it.
        core=[]
        for old in range(max(start,f-250),f+1,2):
            x,y,s,on=history_nozzle(old,n)
            if not on:continue
            age=(f-old)/30;fade=max(.15,1-age/11)
            r=(3.5+min(10,age*2.8))*max(.6,s)
            core.append((x+math.sin(old*.17+age*.8)*min(9,age*2.3),y+5+min(18,age*3),r,r*2.0,114*fade))
        soft_clouds(fx,core,2.2)
    return fx
def stage_scene(f):
    # Complete timeline: 1800 frames at 30 fps. All time-driven effects deterministic.
    t=f/30;im=base_world().copy();obj=layer();d=D(obj)
    tower(d);equipment(d)
    number=1 if f<339 else 2 if f<561 else 3 if f<782 else 4
    failed=0 if f<228 else 1 if f<450 else 2 if f<671 else 3
    success=f>=1336
    title="THREE FAILURES";sub="2006 — 2008  /  ONE BREAKTHROUGH"
    pose="watch";rocket_on=True;rocket_base=854.;rx=357.;angle=0.;rs=1.;part="full"
    flight=False;fire=False;strength=1;lift=0.;elapsed=0;zoom=1.;panx=0;pany=0
    # Return to original pad in each attempt. Smooth time functions avoid teleporting within shots.
    if 118<=f<339:
        elapsed=(f-118)/30;q=elapsed/3.67
        title="FLIGHT 01";sub="MARCH 2006  /  FIRST ATTEMPT"
        if f<228:
            flight=True;fire=True;lift=345*ease(q);rx+=45*q*q;angle=.14*q
        else:
            v=(f-228)/110;title="FAILED 01";sub="LOST AFTER LIFTOFF";pose="sad"
            if v<.66:
                k=v/.66;flight=True;lift=345*(1-k*k);rx=402+111*k;angle=.14+1.55*k;rs=1-.67*smooth(k);fire=k<.47
            else:rocket_on=False
    elif 339<=f<561:
        elapsed=(f-339)/30;q=elapsed/3.7
        title="FLIGHT 02";sub="MARCH 2007  /  SECOND ATTEMPT"
        if f<450:flight=True;fire=True;lift=550*ease(q);rx+=30*q*q;rs=1-.33*smooth(q)
        else:
            v=(f-450)/111;title="FAILED 02";sub="ORBIT NOT REACHED";pose="sad"
            if v<.65:
                flight=True;fire=v<.18;rs=.67-.30*v;part="upper"
                lift=550+40*math.sin(v*4)+261*rs;rx=387+50*v;angle=.10+1.0*v
            else:rocket_on=False
    elif 561<=f<782:
        elapsed=(f-561)/30;q=elapsed/3.67
        title="FLIGHT 03";sub="AUGUST 2008  /  THIRD ATTEMPT"
        if f<671:flight=True;fire=True;lift=560*ease(q);rs=1-.40*smooth(q);rx+=20*q*q
        else:
            v=(f-671)/111;title="FAILED 03";sub="STAGE SEPARATION";pose="sad";rocket_on=False
            if v<.75:
                flight=True;lift=560;rs=.60
                gap=24*math.sin(math.pi*sat(v/.64))
                lower_base=345+18*v;upper_base=lower_base-261*rs-gap
                paste_rocket(obj,377+16*v,lower_base,rs,.04,3,"lower")
                paste_rocket(obj,377+16*v,upper_base,rs,-.10*v,3,"upper")
                if .45<v<.67:glow(obj,377,lower_base-261*rs,24,32)
    elif 782<=f<882:
        title="ONE MORE TRY.";sub="SEPTEMBER 28, 2008  /  FLIGHT 04";pose="work"
        zoom=1+.10*smooth((f-782)/100);panx=-14;pany=42
    elif 882<=f<1115:
        elapsed=(f-882)/30;q=elapsed/(233/30)
        title="FLIGHT 04" if f<1004 else "LIFTOFF"
        sub="SEPTEMBER 28, 2008  /  FALCON 1"
        flight=True;fire=True;strength=1.2
        lift=620*smooth(q);rx+=16*q;rs=1-.55*smooth(q);pose="watch"
    elif 1115<=f<1336:
        # Dedicated clean high-altitude graphic replaces the pad at the stage transition.
        return space_scene(f,False)
    elif 1336<=f<1558:return space_scene(f,True)
    elif 1558<=f:
        rocket_on=False;pose="cheer";title="THREE FAILURES. ONE SUCCESS.";sub="SEPTEMBER 28, 2008  /  ORBIT ACHIEVED"
        zoom=1+.12*smooth((f-1558)/190);panx=24*smooth((f-1558)/190);pany=38*smooth((f-1558)/190)
        if f>=1668:title="ONE MORE TRY";sub="CHANGED EVERYTHING."
        if f>=1773:title="THE FOURTH ATTEMPT";sub="2006 — 2008"
        # Distant fading trail is a memory of the successful flight.
        points=[(354+i*.65,850-i*7,5+i*.02,10,30*(1-i/95)) for i in range(95)]
        soft_clouds(obj,points,4)
    # Ground contacts remain fixed; gestures vary with the narrative and beat.
    # For the preparation shot the lead straightens, the engineer checks the
    # console and the other tightens a connection. No repeated foot sliding.
    action=1.
    if 782<=f<882:action=.62+.38*math.sin((f-782)*.12)
    if f>=1558:action=smooth((f-1558)/20)
    person(d,465,GROUND-3,1,pose,t*4,-1,action)
    person(d,557,GROUND-3,.92,"work" if pose!="cheer" else "cheer",t*5,-1,action)
    person(d,114,GROUND-3,.86,"work" if pose=="work" else ("cheer" if pose=="cheer" else "watch"),t*4.7,1,action)
    if 782<=f<882:
        # A practical console indicator responds to each work gesture.
        for i in range(3):
            pulse=.5+.5*math.sin((f-782)*.14+i*1.7)
            d.ellipse((506+i*7,830,509+i*7,833),fill=mix((48,94,79),GREEN,pulse))
        # Retracting access arm: draw a visible compact sliding rail.
        q=smooth((f-790)/70)
        d.line((231,401,340-85*q,401),fill=(146,151,163,255),width=3)
        d.rectangle((336-85*q,397,343-85*q,405),fill=(212,168,80,255))
    if rocket_on:
        rocket_base-=lift
        if flight and fire:exhaust(obj,rx,rocket_base,angle,elapsed,strength,rs,floor=GROUND)
        paste_rocket(obj,rx,rocket_base,rs,angle,number,part)
    # Motion-history vapor remains after ignition fails; all layers share camera.
    fx=layer()
    if 118<=f<782 or 882<=f<1115:
        fx=trail_layer(f,number)
    reflect(im,obj,.60);reflect(im,fx,.21)
    im.alpha_composite(obj);im.alpha_composite(fx)
    if flight and fire and rocket_on:
        q=sat(elapsed/2.1)
        glow(im,rx,rocket_base+7,37*rs,76 if number==4 else 45)
        glow(im,357,GROUND+3,70*q,38 if number==4 else 20)
        if number==4 and elapsed<.7:
            # Localized bass-drop flash and its reflected light, not a white screen.
            hit=(1-elapsed/.7)**2
            glow(im,357,GROUND-14,85+25*elapsed,115*hit,(255,183,83))
            glow(im,357,GROUND-7,36,175*hit,(255,239,190))
            glow(im,357,GROUND+19,60,46*hit,(239,145,44))
        fg=layer()
        exhaust(fg,rx,rocket_base,angle,elapsed,strength,rs,floor=GROUND)
        paste_rocket(fg,rx,rocket_base,rs,angle,number,part)
        im.alpha_composite(fg)
    if 228<=f<339:
        v=(f-228)/111
        if .55<v<.83:
            q=math.sin(math.pi*(v-.55)/.28)
            glow(im,605,839,38+30*q,105*q)
            soft_clouds(im,[(605+math.sin(i*1.9)*32,838-5*i,10+i,8+i,85*q) for i in range(9)],5)
    if flight:
        if rocket_on:shift=max(0,382-(rocket_base-({"full":385,"upper":126,"lower":261}[part])*rs))
        else:shift=270 if 671<=f<782 else 0
        im=shift_camera(im,min(360,shift))
    im=crop_camera(im,zoom,panx,pany)
    hud(im,f,title,sub,failed,success,number if not success else 0,end=f>=1773)
    # A small nameplate anchored over the lead character in pad scenes.
    if not flight and f<1336:
        d=D(im);d.rounded_rectangle((413,755,503,773),radius=2,fill=(9,12,22,235));txt(d,458,764,"ELON MUSK",10,WHITE)
    return im.convert("RGB")
@lru_cache(maxsize=2)
def earth_disk(orbit):
    # Original analytic 2D planet illustration. No image source or 3D sphere.
    cx,cy,r=360,1790 if orbit else 1880,1020
    yy=np.arange(H*S,dtype=np.float32)[:,None]/S
    xx=np.arange(W*S,dtype=np.float32)[None,:]/S
    d=np.sqrt((xx-cx)**2+(yy-cy)**2)
    rng=np.random.default_rng(441 if orbit else 440)
    def field(seed_size,octaves):
        total=np.zeros((H*S,W*S),np.float32);amp=1.;norm=0.
        for k in range(octaves):
            n=seed_size*(2**k)
            small=Image.fromarray(rng.integers(0,256,(n,n),dtype=np.uint8),"L")
            v=np.asarray(small.resize((W*S,H*S),Image.Resampling.BICUBIC),np.float32)/255.
            total+=v*amp;norm+=amp;amp*=.53
        return total/norm
    continents=field(5,5)
    clouds=field(9,5)
    detail=field(27,3)
    inside=d<=r
    depth=np.sqrt(np.maximum(0,1-(d/r)**2))
    light=np.clip(.37+.56*depth+.14*(1-xx/W),.25,1.0)
    coast=np.clip((continents-.49)/.05,0,1)
    ocean=np.stack([12+9*detail,32+24*detail,64+43*detail],axis=-1)
    land=np.stack([31+47*detail,58+46*detail,61+26*detail],axis=-1)
    rgb=ocean*(1-coast[:,:,None])+land*coast[:,:,None]
    cloud=np.clip((clouds-.54)/.20,0,.82)*.48
    cloud*=np.clip((r-d)/22,0,1)
    rgb=rgb*(1-cloud[:,:,None])+np.array([135,164,191],np.float32)*cloud[:,:,None]
    rgb*=light[:,:,None]
    limb=np.exp(-((r-d)/9.5)**2)*inside
    rgb=rgb*(1-limb[:,:,None]*.8)+np.array([108,171,222],np.float32)*limb[:,:,None]*.8
    a=np.zeros((H*S,W*S,4),np.uint8)
    a[:,:,:3]=np.clip(rgb,0,255).astype(np.uint8);a[:,:,3]=np.where(inside,255,0).astype(np.uint8)
    outer=np.zeros_like(a);outer[:,:,:3]=(75,134,203)
    outer[:,:,3]=(np.exp(-np.maximum(0,d-r)/8.5)*64*(d>r)).astype(np.uint8)
    im=Image.fromarray(outer,"RGBA");im.alpha_composite(Image.fromarray(a,"RGBA"))
    return im
def space_scene(f,orbit):
    im=new("RGBA",(W,H),(*NAVY,255));d=D(im);rnd=random.Random(208)
    for i in range(140):
        x=rnd.randrange(W);y=rnd.randrange(H);v=rnd.randint(39,135)
        d.ellipse((x,y,x+1,y+1),fill=(v,v+5,min(255,v+19),255))
    u=sat((f-(1336 if orbit else 1115))/(222 if orbit else 221))
    im.alpha_composite(earth_disk(orbit))
    obj=layer()
    if orbit:
        d=D(obj)
        # Constant-radius visual orbit offset, concentric with the Earth limb.
        radius=1270.;cy=1790.
        def oy(x):return cy-math.sqrt(radius**2-(x-360)**2)
        pts=[(65+590*i/100,oy(65+590*i/100)) for i in range(101)]
        for i in range(0,100,4):d.line(pts[i:i+3],fill=(119,157,193,125),width=2)
        x=145+430*u;y=oy(x)
        slope=(x-360)/math.sqrt(radius**2-(x-360)**2)
        tangent=math.atan2(1,-slope)
        paste_rocket(obj,x,y,1.12,tangent,4,"upper")
        glow(obj,x-42,y+16,18,32,(124,178,244))
        title="ORBIT ACHIEVED";sub="SEPTEMBER 28, 2008  /  SUCCESS"
    else:
        # Start with stages joined and keep the upper-stage nose below the HUD.
        q=smooth(u);x=350+45*q;lower_base=852+8*q;upper_base=630-100*q
        lower=layer()
        paste_rocket(lower,x-42*q,lower_base,.85,-.32*q,4,"lower")
        if u>.68:
            arr=np.asarray(lower).copy();arr[:,:,3]=(arr[:,:,3]*max(0,1-(u-.68)/.32)).astype(np.uint8)
            lower=Image.fromarray(arr,"RGBA")
        obj.alpha_composite(lower)
        paste_rocket(obj,x+44*q,upper_base,.94,.20*q,4,"upper")
        if u>.22:exhaust(obj,x+44*q,upper_base,.20*q,u*7,.6,.8)
        title="STAGE SEPARATION";sub="FLIGHT 04  /  THE UPPER STAGE CONTINUES"
    im.alpha_composite(obj);hud(im,f,title,sub,3,orbit,4 if not orbit else 0)
    return im.convert("RGB")
def render(f,width=720):
    global S
    assert 0<=f<1800
    target=2 if width==1440 else 1
    if target!=S:
        S=target;sky.cache_clear();skyline.cache_clear();base_world.cache_clear();earth_disk.cache_clear();rocket_sprite.cache_clear()
    im=stage_scene(f)
    if im.width!=width:im=im.resize((width,width*16//9),Image.Resampling.LANCZOS)
    return im
