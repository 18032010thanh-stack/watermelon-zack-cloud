"""Deterministic 1080x1920 assembly. Executed on GitHub after Blender lane renders.

No source-video imagery is used in the output. Reference overlays are rebuilt.
"""
from __future__ import annotations
import argparse
import json
import math
from functools import lru_cache
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
LANES = ['madness', 'obsession', 'discipline', 'motivation']
COLORS = {'madness':'#BCEE09','obsession':'#FD3F49','discipline':'#3481FA','motivation':'#FDC325'}

@lru_cache(64)
def font(size, bold=True):
    name='DejaVuSans-Bold.ttf' if bold else 'DejaVuSans.ttf'
    path=ROOT/'assets'/'fonts'/name
    if not path.exists():path=Path('/usr/share/fonts/truetype/dejavu')/name
    return ImageFont.truetype(str(path),size)

def text_layer(text, size, color, stroke=3, width=None, tracking=0, outline_color='#090504'):
    f=font(size)
    bbox=f.getbbox(text)
    natural=math.ceil(f.getlength(text)+tracking*max(0,len(text)-1))
    pad=stroke+3
    out=Image.new('RGBA',(natural+2*pad,bbox[3]-bbox[1]+2*pad))
    d=ImageDraw.Draw(out)
    if tracking:
        x=pad
        for c in text:
            d.text((x,pad-bbox[1]),c,font=f,fill=color,stroke_width=stroke,stroke_fill=outline_color)
            x+=f.getlength(c)+tracking
    else:
        d.text((pad,pad-bbox[1]),text,font=f,fill=color,stroke_width=stroke,stroke_fill=outline_color)
    if width is not None and out.width != width:
        out=out.resize((width,out.height),Image.Resampling.LANCZOS)
    return out

def overlay_text(image,text,x,y,size=30,color='white',stroke=3,center=False,width=None,tracking=0,alpha=1,outline_color='#090504'):
    layer=text_layer(text,size,color,stroke,width,tracking,outline_color)
    if alpha<1:
        layer.putalpha(layer.getchannel('A').point(lambda a:round(a*max(0,alpha))))
    if center: x-=layer.width//2
    image.alpha_composite(layer,(round(x),round(y)))

def mascot(image,t):
    # Deliberate reconstruction of the supplied reference's header mascot.
    # Source attribution stays visible; no claim to the original project.
    layer=Image.new('RGBA',image.size)
    d=ImageDraw.Draw(layer)
    x,y=936,128
    if 13<t<15:
        y+=math.sin(math.pi*(t-13)/2)*240
    pts=[[(x+4,y+26),(x+2,y+110),(x-45,y+111),(x-32,y+152)],
         [(x+4,y+26),(x-8,y+103),(x-47,y+103),(x-42,y+151)],
         [(x+4,y+26),(x+26,y+108)],[(x+4,y+26),(x-35,y+99)]]
    for p in pts:
        d.line(p,fill='#020207',width=11,joint='curve')
        d.line(p,fill='#F2F2E8',width=6,joint='curve')
        d.line(p,fill='#020207',width=3,joint='curve')
    d.ellipse((x-20,y-20,x+20,y+20),fill='#010204',outline='#F6F7EF',width=2)
    d.polygon([(x-16,y-5),(x-3,y+3),(x-6,y+6),(x-14,y+3)],fill='white')
    d.polygon([(x+16,y-5),(x+3,y+3),(x+6,y+6),(x+14,y+3)],fill='white')
    image.alpha_composite(layer)
    overlay_text(image,'VARKYN',879,72,21,'white',1,tracking=2)

@lru_cache(1)
def header_base():
    im=Image.new('RGBA',(1080,1920),'#030209')
    d=ImageDraw.Draw(im)
    for y in range(250):
        k=y/250
        d.line((0,y,1080,y),fill=(round(3+14*k*k),round(2+6*k*k),round(9+3*k*k),255))
    overlay_text(im,'WHO ESCAPES',540,59,72,'#F8F8F8',2,True,570,1)
    title=text_layer('THE FIRE?',84,'#FF8D00',7,width=480,tracking=0)
    glow=Image.new('RGBA',im.size)
    glow.alpha_composite(title,(300,141))
    im.alpha_composite(glow.filter(ImageFilter.GaussianBlur(12)))
    im.alpha_composite(title,(300,141))
    return im

def screen_dialogue(lane,t):
    # Screen text reconstructed from observed keyframes, not an audio transcript.
    cues={
      'madness':[(17.0,20.2,'HAHA!'),(23.0,25.1,'HA! Still going!'),(41.9,44.5,'HA! Made it...')],
      'obsession':[(6.35,7.65,'Nothing will stop me.'),(565/60,10.8,'Out of my way!'),(26.3,27.8,"Wait! I'm still here!"),(27.8,28.7,"I'll get you out."),(38.8,40.8,'Not now...'),(44.1,46.5,"I can't stop now!")],
      'discipline':[(22.1,23.7,'Hold still.'),(41.8,44.5,'Hang on. Almost there.')],
      'motivation':[(0.3,2.8,"Easy! I've got this!"),(5.6,8.5,"I can't do this anymore..."),(15.3,17.4,'Please help me!'),(17.4,19.1,"I've got you!"),(28.0,29.5,'Damn it...'),(30.0,33.0,"I can't leave you here."),(36.4,38.5,'Go! Get out!'),(41.5,44.0,'Keep going!')]
    }
    return next((text for a,b,text in cues[lane] if a<=t<b),'')

def rank_fade(frame,start):
    return max(0,min(1,(frame-start+1)/18))

def lane_overlays(im,lane,frame,state=None):
    t=frame/60
    label=lane.upper()
    color=COLORS[lane]
    if lane=='obsession' and 685<=frame<2452: label='MANIA'
    if lane=='motivation' and frame>=2034: label='PURPOSE';color='#FFF4C4'
    # MANIA white/black environment flash is rendered in Blender, preserving
    # the outlined actor and rubble instead of erasing the complete lane.
    if lane=='motivation' and 2034<=frame<=2114:
        # Environment flash now rendered in Blender, keeping slab and actor visible.
        if frame<=2076: overlay_text(im,'PURPOSE',255,130,70,'#FFFBE2',3,True,outline_color='#C6A73B')
    d=ImageDraw.Draw(im)
    if lane=='obsession' and (175<=frame<685 or 1710<=frame<2910):
        # The reference crops feet below its action strip; these are masks,
        # not invented visible ground contacts for the hidden endpoints.
        d.rectangle((0,348 if frame>=1710 else 346,1079,377),fill='#000000')
        top=round(28*max(0,min(1,(frame-1710)/24))) if frame>=1710 else 20
        if top:d.rectangle((0,0,1079,top-1),fill='#000000')
    d.ellipse((16,17,30,31),fill=color,outline='#1C140E',width=1)
    if label=='MANIA':
        overlay_text(im,label,36,4,30,'#080307',2,tracking=1.2,outline_color=color)
    else:
        overlay_text(im,label,36,4,30,color,3,tracking=1.2)
    if lane=='obsession' and frame>=1483:
        rank_x=36+text_layer(label,30,color,2 if label=='MANIA' else 3,tracking=1.2).width+4
        overlay_text(im,'· 1ST',rank_x,4,30,'#FFB1B1',3,False,alpha=rank_fade(frame,1483))
    if lane=='madness' and frame>=2413:
        overlay_text(im,'· 2ND',232,4,30,'#E5F3A4',3,alpha=rank_fade(frame,2413))
    if lane=='discipline' and frame>=2692:
        overlay_text(im,'· 3RD · 1 SAVED',252,4,30,'#AAD3FF',3,alpha=rank_fade(frame,2692))
    if lane=='motivation' and frame>=2370:
        crossings=[2370,2490,2550,2670,2695,2890]
        n=sum(frame>=i for i in crossings)
        overlay_text(im,f'· {n} SAVED',218,4,29,'#FBEFA6',3)
    if lane=='obsession' and 687<=frame<=743:
        d.line((0,375,1079,375),fill='#94323E',width=2)
    if lane=='obsession' and 687<=frame<750:
        fade=max(0.,min(1.,(750-frame)/18.))
        overlay_text(im,'MANIA',310,91,66,'#070307',2,True,alpha=fade,outline_color='#FD3F49')
    dialog=screen_dialogue(lane,t)
    if dialog:
        alpha=min(1.,max(0.,(frame-564)/4)) if lane=='obsession' and dialog=='Out of my way!' else 1.
        spoken_by_red=lane=='obsession' and not dialog.startswith('Wait!')
        dialog_color=COLORS['obsession'] if spoken_by_red else '#FFFFFF'
        dialog_x=770 if spoken_by_red else 570
        overlay_text(im,dialog,dialog_x,57,28 if lane=='obsession' else 25,dialog_color,3,True,alpha=alpha)
    # Lane separators stay in screen coordinates, without clipping lower-floor motion.
    d=ImageDraw.Draw(im)
    d.line((0,0,1079,0),fill='#77604A',width=2)
    d.line((0,377,1079,377),fill='#140D0A',width=3)
    return im

def compose(frame,lane_paths,out,state_paths=None):
    im=header_base().copy()
    for i,lane in enumerate(LANES):
        p=Path(lane_paths[lane])
        with Image.open(p) as src:
            src.load()
            if src.size!=(1080,378):
                raise ValueError(f'Wrong lane size {p}: {src.size}')
            strip=src.convert('RGBA')
        strip=lane_overlays(strip,lane,frame)
        im.alpha_composite(strip,(0,250+378*i))
    mascot(im,frame/60)
    out=Path(out);out.parent.mkdir(parents=True,exist_ok=True)
    im.convert('RGB').save(out)
    return out

def replace_lane(frame,base_image_path,new_lane_png,out_path):
    """Replace Red only in a decoded, provenance-checked R6 canvas.

    No original-reference pixels are used. The caller verifies that every
    pixel outside this exact strip is unchanged before video encoding.
    """
    with Image.open(base_image_path) as src:
        src.load()
        if src.size!=(1080,1920):raise ValueError('Wrong R6 canvas size')
        canvas=src.convert('RGB')
    with Image.open(new_lane_png) as src:
        src.load()
        if src.size!=(1080,378):raise ValueError('Wrong Red render size')
        strip=src.convert('RGBA')
    strip=lane_overlays(strip,'obsession',frame)
    canvas.paste(strip.convert('RGB'),(0,628))
    out=Path(out_path);out.parent.mkdir(parents=True,exist_ok=True)
    canvas.save(out)
    return out

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--input',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--frames',required=True)
    a=p.parse_args()
    frames=[int(x) for x in a.frames.split(',')]
    for f in frames:
        paths={lane:a.input/lane/f'frame_{f:06d}.png' for lane in LANES}
        compose(f,paths,a.output/f'FIRE_F{f:06d}.png')
        print(f'COMPOSED frame={f}',flush=True)

if __name__=='__main__': main()
