"""Deterministic illustrated geometry command buffer; source coordinates 1080x1920."""
import math
from dataclasses import dataclass

W,H=1080,1920

def rgb(color):
    if isinstance(color,str):
        q=color.lstrip('#')
        return tuple(int(q[i:i+2],16)/255 for i in (0,2,4))
    return tuple(color[:3])

def mix(a,b,t):
    aa,bb=rgb(a),rgb(b)
    return tuple(x*(1-t)+y*t for x,y in zip(aa,bb))

class Canvas:
    def __init__(self,camera=None):
        self.commands=[]
        self.camera=camera or {}
        self.zoom=float(self.camera.get('zoom',1))
        self.cx=float(self.camera.get('cx',540));self.cy=float(self.camera.get('cy',1100))
        self.dx=float(self.camera.get('dx',0))+float(self.camera.get('shake_x',0));self.dy=float(self.camera.get('dy',0))+float(self.camera.get('shake_y',0))
        self.roll=float(self.camera.get('roll',0))
    def point(self,p):
        x=(p[0]-self.cx)*self.zoom;y=(p[1]-self.cy)*self.zoom
        if self.roll:
            c,s=math.cos(self.roll),math.sin(self.roll);x,y=c*x-s*y,s*x+c*y
        return (x+self.cx+self.dx,y+self.cy+self.dy)
    def emit(self,kind,layer=0,opacity=1,**kw):
        if opacity<=0.0005:return
        # Conservative image-plane culling; positions are already projected.
        # Off-screen world geometry cannot affect this emission-only scene.
        margin=20.0+float(kw.get('width',0))*0.5
        if kind in ('poly','line'):
            pts=kw['points']
            if not pts:return
            xs,ys=zip(*pts)
            if max(xs)<-margin or min(xs)>W+margin or max(ys)<-margin or min(ys)>H+margin:return
        elif kind=='glow':
            r=kw['radius']+margin;x,y=kw['x'],kw['y']
            if x+r<0 or x-r>W or y+r<0 or y-r>H:return
        elif kind=='text':
            r=max(kw['size']*len(kw['text'])*1.5,kw['size']*2)+margin;x,y=kw['x'],kw['y']
            if x+r<0 or x-r>W or y+r<0 or y-r>H:return
        self.commands.append(dict(kind=kind,layer=float(layer),opacity=min(1,float(opacity)),**kw))
    def polygon(self,points,fill,stroke=None,width=1,layer=0,opacity=1):
        p=[self.point(q) for q in points]
        self.emit('poly',layer,opacity,points=p,color=fill)
        if stroke:self._line(p+[p[0]],stroke,width*self.zoom,layer+.001,opacity)
    def _line(self,points,color,width,layer,opacity):
        self.emit('line',layer,opacity,points=list(points),color=color,width=width)
    def line(self,points,color,width,layer=0,opacity=1):
        self._line([self.point(q) for q in points],color,width*self.zoom,layer,opacity)
    def circle(self,x,y,r,fill,stroke=None,width=1,layer=0,opacity=1):
        self.ellipse(x,y,r,r,fill,stroke,width,layer,opacity)
    def ellipse(self,x,y,rx,ry,fill,stroke=None,width=1,layer=0,opacity=1,angle=0):
        pts=[];steps=max(16,min(80,int(max(rx,ry)*self.zoom*1.5)))
        ca,sa=math.cos(angle),math.sin(angle)
        for i in range(steps):
            a=2*math.pi*i/steps;u=rx*math.cos(a);v=ry*math.sin(a)
            pts.append((x+u*ca-v*sa,y+u*sa+v*ca))
        self.polygon(pts,fill,stroke,width,layer,opacity)
    def text(self,x,y,text,size,color,layer=0,anchor='center',stroke=None,stroke_width=0,opacity=1,world=False,angle=0):
        x,y=self.point((x,y));sz=size*self.zoom if world else size
        self.emit('text',layer,opacity,x=x,y=y,text=str(text),size=sz,color=color,anchor=anchor,stroke=stroke,stroke_width=stroke_width,angle=angle,label=not world)
    def glow(self,x,y,radius,color,intensity=.3,layer=0):
        # Production uses a continuous analytic falloff in one transparent plane.
        x,y=self.point((x,y))
        self.emit('glow',layer,min(.95,intensity),x=x,y=y,radius=radius*self.zoom,color=color)
    def rect(self,x,y,w,h,fill,stroke=None,width=1,layer=0,opacity=1):
        self.polygon([(x,y),(x+w,y),(x+w,y+h),(x,y+h)],fill,stroke,width,layer,opacity)
    def overlay(self,color,opacity,layer=10000):
        self.emit('poly',layer,opacity,points=[(-100,-100),(W+100,-100),(W+100,H+100),(-100,H+100)],color=color)
    def sorted(self):
        return sorted(enumerate(self.commands),key=lambda x:(x[1]['layer'],x[0]))

class TransformCanvas:
    def __init__(self,parent,x=0,y=0,angle=0,scale=1,opacity=1,layer=0):
        self.parent=parent;self.x=x;self.y=y;self.angle=angle;self.scale=scale;self.opacity=opacity;self.layer=layer
    def p(self,p):
        c,s=math.cos(self.angle),math.sin(self.angle);x,y=p[0]*self.scale,p[1]*self.scale
        return (self.x+x*c-y*s,self.y+x*s+y*c)
    def polygon(self,points,fill,stroke=None,width=1,layer=0,opacity=1):
        self.parent.polygon([self.p(p) for p in points],fill,stroke,width*self.scale,self.layer+layer,self.opacity*opacity)
    def line(self,points,color,width,layer=0,opacity=1):
        self.parent.line([self.p(p) for p in points],color,width*self.scale,self.layer+layer,self.opacity*opacity)
    def circle(self,x,y,r,fill,stroke=None,width=1,layer=0,opacity=1):
        p=self.p((x,y));self.parent.circle(*p,r*self.scale,fill,stroke,width*self.scale,self.layer+layer,self.opacity*opacity)
    def ellipse(self,x,y,rx,ry,fill,stroke=None,width=1,layer=0,opacity=1,angle=0):
        p=self.p((x,y));self.parent.ellipse(*p,rx*self.scale,ry*self.scale,fill,stroke,width*self.scale,self.layer+layer,self.opacity*opacity,angle+self.angle)
    def text(self,x,y,text,size,color,layer=0,anchor='center',stroke=None,stroke_width=0,opacity=1,**kw):
        p=self.p((x,y));self.parent.text(*p,text,size*self.scale,color,self.layer+layer,anchor,stroke,stroke_width*self.scale,self.opacity*opacity,world=True,angle=self.angle+kw.get('angle',0))
    def glow(self,x,y,radius,color,intensity=.3,layer=0):
        p=self.p((x,y));self.parent.glow(*p,radius*self.scale,color,intensity*self.opacity,self.layer+layer)
    def rect(self,x,y,w,h,fill,stroke=None,width=1,layer=0,opacity=1):
        self.polygon([(x,y),(x+w,y),(x+w,y+h),(x,y+h)],fill,stroke,width,layer,opacity)


def raster_debug(canvas,path,width=540,supersample=2):
    """Quick authoring proof only. Production files are generated by Blender."""
    from PIL import Image,ImageDraw,ImageFont
    scale=width/W*supersample
    image=Image.new('RGB',(round(W*scale),round(H*scale)),(0,0,0))
    fonts={}
    for _,cmd in canvas.sorted():
        opaque=cmd['opacity']>=.9999
        ov=image if opaque else Image.new('RGBA',image.size,(0,0,0,0));d=ImageDraw.Draw(ov)
        color=tuple(round(x*255) for x in rgb(cmd['color']))+(round(cmd['opacity']*255),)
        if cmd['kind']=='poly':d.polygon([(x*scale,y*scale) for x,y in cmd['points']],fill=color)
        elif cmd['kind']=='line':
            pts=[(x*scale,y*scale) for x,y in cmd['points']];wid=max(1,round(cmd['width']*scale));d.line(pts,fill=color,width=wid,joint='curve')
            rr=wid/2
            for x,y in pts:d.ellipse((x-rr,y-rr,x+rr,y+rr),fill=color)
        elif cmd['kind']=='glow':
            # Diagnostic approximation; the production shader is continuous.
            for j in range(24,0,-1):
                rr=cmd['radius']*j/24*scale
                a=round(cmd['opacity']*255*.09*(1-j/26))
                cc=color[:3]+(a,)
                d.ellipse((cmd['x']*scale-rr,cmd['y']*scale-rr,cmd['x']*scale+rr,cmd['y']*scale+rr),fill=cc)
        elif cmd['kind']=='text':
            sz=max(1,round(cmd['size']*scale));font=fonts.setdefault(sz,ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',sz))
            anchor={'center':'mm','left':'lm','right':'rm'}.get(cmd['anchor'],'mm')
            scol=tuple(round(x*255) for x in rgb(cmd.get('stroke') or '#000000'))+(color[3],)
            d.text((cmd['x']*scale,cmd['y']*scale),cmd['text'],font=font,anchor=anchor,fill=color,stroke_width=round(cmd.get('stroke_width',0)*scale),stroke_fill=scol)
        if not opaque:image=Image.alpha_composite(image.convert('RGBA'),ov).convert('RGB')
    image.resize((width,round(H*width/W)),Image.Resampling.LANCZOS).save(path)
