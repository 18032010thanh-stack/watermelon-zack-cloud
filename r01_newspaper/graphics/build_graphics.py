"""Generate R01 Vietnamese print graphics from code, not from source-frame crops.
Uses Pillow and fontTools. No network, image models, or Blender required.
"""
from pathlib import Path
import json, shutil, unicodedata, html, math
from PIL import Image, ImageDraw, ImageFont, ImageOps
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen

ROOT=Path(__file__).resolve().parent
FONTS={
 'serif':('LiberationSerif-Regular.ttf','Liberation Serif','normal','normal'),
 'serif_bold':('LiberationSerif-Bold.ttf','Liberation Serif','bold','normal'),
 'sans':('LiberationSans-Regular.ttf','Liberation Sans','normal','normal'),
 'sans_bold':('LiberationSans-Bold.ttf','Liberation Sans','bold','normal'),
 'sans_bold_italic':('LiberationSans-BoldItalic.ttf','Liberation Sans','bold','italic'),
}
FONT_DIR=ROOT/'fonts';FONT_DIR.mkdir(parents=True,exist_ok=True)
for filename,*_ in FONTS.values():
 dst=FONT_DIR/filename
 if not dst.exists():shutil.copy2(Path('/usr/share/fonts/truetype/liberation')/filename,dst)
license_dst=FONT_DIR/'LIBERATION_LICENSE.txt'
if not license_dst.exists():shutil.copy2('/usr/share/doc/fonts-liberation/copyright',license_dst)
TT={k:TTFont(FONT_DIR/v[0]) for k,v in FONTS.items()}
META=[]

def rgba(hexcolor):
 if hexcolor=='none':return(0,0,0,0)
 h=hexcolor.lstrip('#');return tuple(int(h[i:i+2],16) for i in (0,2,4))+(255,)

def fnt(k,size):return ImageFont.truetype(str(FONT_DIR/FONTS[k][0]),round(size))

def text_width(t,k,size):
 tt=TT[k];cmap=tt.getBestCmap();units=tt['head'].unitsPerEm
 return sum(tt['hmtx'][cmap[ord(c)]][0] for c in t)*size/units

def svg_glyph_text(t,k,size,x,baseline,fill):
 tt=TT[k];cmap=tt.getBestCmap();gs=tt.getGlyphSet();units=tt['head'].unitsPerEm
 parts=[];advance=0
 for c in t:
  pen=SVGPathPen(gs);g=cmap[ord(c)];gs[g].draw(pen);d=pen.getCommands()
  if d:parts.append(f'<path transform="translate({advance} 0)" d="{d}"/>')
  advance+=tt['hmtx'][g][0]
 return f'<g aria-label="{html.escape(t,quote=True)}" fill="{fill}" transform="translate({x:.3f} {baseline:.3f}) scale({size/units:.8f} {-size/units:.8f})">'+''.join(parts)+'</g>'

class Plate:
 def __init__(self,name,w,h,bg=None):
  self.name=name;self.w=w;self.h=h;self.ink=Image.new('RGBA',(w,h),(0,0,0,0));self.draw=ImageDraw.Draw(self.ink)
  self.bg=bg;self.svg=[];self.svgt=[];self.texts=[]
 def add(self,s):self.svg.append(s);self.svgt.append(s)
 def rect(self,box,fill='none',stroke=None,width=1):
  x,y,w,h=box;self.draw.rectangle([x,y,x+w,y+h],fill=rgba(fill) if fill!='none' else None,outline=rgba(stroke) if stroke else None,width=width)
  self.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}"'+(f' stroke="{stroke}" stroke-width="{width}"' if stroke else '')+'/>')
 def line(self,xy,fill,width):
  self.draw.line(xy,fill=rgba(fill),width=width)
  self.add(f'<line x1="{xy[0]}" y1="{xy[1]}" x2="{xy[2]}" y2="{xy[3]}" stroke="{fill}" stroke-width="{width}"/>')
 def ellipse(self,box,fill):
  x,y,w,h=box;self.draw.ellipse([x,y,x+w,y+h],fill=rgba(fill));self.add(f'<ellipse cx="{x+w/2}" cy="{y+h/2}" rx="{w/2}" ry="{h/2}" fill="{fill}"/>')
 def text(self,t,box,k='sans_bold',size=100,fill='#101010',align='center',stroke_width=0,stroke_fill=None):
  t=unicodedata.normalize('NFC',t);x,y,w,h=box
  missing=[c for c in t if ord(c) not in TT[k].getBestCmap()]
  if missing:raise ValueError((self.name,k,'missing glyphs',missing))
  # Fit within the supplied rectangle by the actual outlines, preserving aspect.
  size=min(size,w/max(text_width(t,k,1),.001));size=float(math.floor(size))
  font=fnt(k,size);bb=font.getbbox(t,anchor='ls',features=['-kern']);height=bb[3]-bb[1]
  if height>h:
   size=float(math.floor(size*h/height));font=fnt(k,size);bb=font.getbbox(t,anchor='ls',features=['-kern']);height=bb[3]-bb[1]
  tw=text_width(t,k,size);tx=x+(w-tw)/2 if align=='center' else x
  baseline=y+(h-height)/2-bb[1]
  self.draw.text((tx,baseline),t,font=font,fill=rgba(fill),anchor='ls',features=['-kern'],stroke_width=stroke_width,stroke_fill=rgba(stroke_fill) if stroke_fill else None)
  p=svg_glyph_text(t,k,size,tx,baseline,fill)
  self.svg.append(p)
  _,family,weight,style=FONTS[k]
  self.svgt.append(f'<text x="{tx:.3f}" y="{baseline:.3f}" fill="{fill}" font-family="{family}" font-weight="{weight}" font-style="{style}" font-size="{size}" font-kerning="none">{html.escape(t)}</text>')
  self.texts.append({'text':t,'font_key':k,'font_px':size,'box_px':box,'baseline_px':baseline,'source_status':'VISUALLY_READABLE_REFERENCE_TEXT'})
 def save(self,source_s,description,photo_box=None,status='GENERATED_PRINT_PLATE_NEEDS_IN_SCENE_COMPARISON'):
  bg=Image.new('RGBA',(self.w,self.h),rgba(self.bg) if self.bg else (0,0,0,0));out=Image.alpha_composite(bg,self.ink)
  out.save(ROOT/(self.name+'.png'))
  self.ink.save(ROOT/(self.name+'_ink.png'))
  header=f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" viewBox="0 0 {self.w} {self.h}">'
  paper=f'<rect width="{self.w}" height="{self.h}" fill="{self.bg}"/>' if self.bg else ''
  (ROOT/(self.name+'.svg')).write_text(header+paper+''.join(self.svg)+'</svg>')
  (ROOT/(self.name+'_editable.svg')).write_text(header+paper+''.join(self.svgt)+'</svg>')
  photo=None
  if photo_box:
   x,y,w,h=photo_box;mask=Image.new('L',(self.w,self.h),0);ImageDraw.Draw(mask).rectangle([x,y,x+w-1,y+h-1],fill=255);mask.save(ROOT/(self.name+'_photo_mask.png'))
   photo={'rect_px':photo_box,'rect_uv_top_left':[x/self.w,y/self.h,w/self.w,h/self.h],'mask':self.name+'_photo_mask.png','image_supplied':False,'expected_source':'New render of R01 character or environment; no source video crop embedded','compose_command':f'python graphics/compose_paper_photo.py {self.name} path/to/new_render.png path/to/completed_page.png'}
  META.append({'asset_id':self.name,'dimensions_px':[self.w,self.h],'rgba':True,'background':self.bg,'files':{'png':self.name+'.png','ink':self.name+'_ink.png','outlined_svg':self.name+'.svg','editable_svg':self.name+'_editable.svg'},'text':self.texts,'photo_slot':photo,'source_frame_seconds':source_s,'description':description,'status':status,'origin':'Generated shapes and typography from this script; no cropped reference image inside graphic.'})

PAPER='#fffef4';BLACK='#10100e';GREY='#a5a499';RED='#d90019'

def paper(name,headline,source,photo_kind,rain=False):
 p=Plate(name,2048,2048,PAPER)
 p.rect([48,48,1952,1952],stroke='#78786f',width=3)
 p.line([90,90,1958,90],BLACK,4)
 p.text('BÁO NGÀY MAI',[95,105,1858,240],k='serif',size=250)
 p.line([94,351,1954,351],BLACK,3)
 p.rect([95,369,1858,70],RED)
 p.text('SỐ RA NGÀY MAI · CHƯA SAI LẦN NÀO · GIÁ 2.000 ĐỒNG',[118,378,1812,49],size=54,fill='#fffef6')
 if len(headline)==1:
  p.text(headline[0],[100,476,1848,170],size=157)
  body=730
 else:
  for i,t in enumerate(headline):p.text(t,[100,469+i*150,1848,140],size=145)
  body=810
 p.line([100,body-27,1948,body-27],GREY,3)
 photo=[106,body,876,1940-body]
 p.rect([photo[0]-4,photo[1]-4,photo[2]+8,photo[3]+8],stroke=BLACK,width=4)
 # Source body consists of neutral parallel print rules; do not invent article text.
 for col,(x,w) in enumerate([(1048,416),(1513,423)]):
  line_y=body+4
  i=0
  while line_y<1938:
   short=0 if i%7<5 else (25 if i%7==5 else 65)
   p.line([x,line_y,x+w-short,line_y],GREY,6)
   line_y+=43;i+=1
 if rain:
  # The reference rain page has a flat cloud/rain pictogram; created anew as vector geometry.
  x,y,w,h=photo;p.rect(photo,'#f1f6fb')
  p.ellipse([x+215,y+240,460,240],'#939fae');p.ellipse([x+280,y+120,320,360],'#939fae');p.ellipse([x+135,y+240,330,230],'#939fae')
  for i in range(13):
   dx=x+180+i*44;dy=y+565+(i%3)*22;p.line([dx,dy,dx-32,dy+105],'#468fb4',9)
  p.save(source,'Weather edition with newly drawn rain icon; same masthead family.',None)
 else:p.save(source,'Newspaper print layout with blank photo slot: '+photo_kind,photo,status='TYPOGRAPHY_READY_PHOTO_PENDING_IN_SCENE_COMPARISON')

paper('news_opening',['TIN CỦA NGÀY MAI'],[2.0],'town/street photograph from the new scene')
paper('news_baker',['ÔNG THỢ LÀM BÁNH RÔ','LÀM RƠI BÁNH CƯỚI'],[14.0],'portrait of the recreated baker Rô')
paper('news_hero_headline',['BÉ TRAI 11 TUỔI NHẤN CHÌM CẢ','THỊ TRẤN TRONG BIỂN NƯỚC'],[30.0,150.0],'portrait of the recreated sailor-shirt hero')
paper('news_rain',['NGÀY MAI CÓ MƯA'],[6.0],'rain icon',rain=True)
paper('news_traffic',['KẸT XE TRÊN','ĐƯỜNG CHÍNH'],[8.0],'town/street photograph from the new scene')

# Lettering-only counterparts retain the scene asset's actual wood/paint material.
p=Plate('sign_lottery',1600,1000,'#553125');p.rect([30,35,1540,930],stroke='#724a38',width=8)
p.text('CẤM',[165,105,1270,335],k='sans_bold_italic',size=340,fill='#fff3d6')
p.text('XỔ SỐ',[80,475,1440,350],k='sans_bold_italic',size=325,fill='#fff3d6');p.save([10.0,12.0],'Two-line wooden lottery prohibition sign.')
p=Plate('sign_newsroom',1800,980,'#7d7131');p.rect([80,80,1640,820],'#0b2826')
p.text('TÒA SOẠN',[150,210,1500,230],k='serif_bold',size=210,fill='#fff09b')
p.text('BÁO NGÀY MAI',[130,470,1540,250],k='serif_bold',size=210,fill='#fff09b');p.save([68.0],'Newsroom name plaque, dark green with gold rim.')
for name,lines in [('sign_fifty_years',['50 NĂM','CHƯA SAI','LẦN NÀO']),('sign_fifty_years_exterior',['50 NĂM','CHƯA','SAI','LẦN NÀO'])]:
 p=Plate(name,1100,1500,'#ad9a60');p.rect([40,40,1020,1420],stroke='#e4dcac',width=21);p.rect([78,78,944,1344],'#fffbdc');p.rect([109,109,882,1282],stroke='#d1c68e',width=6)
 h=260 if len(lines)==3 else 215;top=(1500-h*len(lines))/2
 for i,t in enumerate(lines):p.text(t,[150,top+i*h,800,h],k='serif_bold',size=160)
 p.save([68.0,82.0,88.0],'Framed assertion of fifty years without error; line breaks match interior/exterior variant.')
p=Plate('sign_leaving_town',1800,650,'#d5dfe0');p.rect([54,54,1692,542],'#20814b');p.text('RỜI THỊ TRẤN',[135,170,1530,300],size=190,fill='#fffef3');p.save([94.0],'Road sign at the town exit.')
p=Plate('sign_festival_tomorrow',2000,1000,'#af001d');p.rect([40,40,1920,920],stroke='#b8824d',width=8)
p.text('LỄ HỘI THỊ TRẤN',[140,140,1720,300],k='sans_bold_italic',size=215,fill='#fff4d6')
p.text('NGÀY MAI',[180,535,1640,300],k='sans_bold_italic',size=250,fill='#fff4d6');p.save([110.0],'Red festival announcement behind the crowd.')
p=Plate('door_accusation',2048,1200,None)
p.text('KẺ HỦY DIỆT',[70,80,1908,380],k='sans_bold_italic',size=300,fill='#b70013')
p.text('THỊ TRẤN',[220,630,1608,350],k='sans_bold_italic',size=315,fill='#b70013')
# Paint drips visually motivated by the visible source doorway, not extra story content.
for x,lo,hi,length,width in [(195,80,460,110,13),(357,80,460,170,17),(622,80,460,91,11),(896,80,460,142,18),(1220,80,460,121,15),(1480,80,460,106,14),(1780,80,460,158,16),(455,630,980,138,15),(673,630,980,190,17),(1110,630,980,122,16),(1450,630,980,180,15)]:
 alpha=p.ink.getchannel('A');ys=[yy for yy in range(lo,hi) if alpha.getpixel((x,yy))>180]
 if not ys:continue
 y=max(ys)-4
 p.line([x,y,x,y+length],'#b70013',width);p.ellipse([x-width/2,y+length-width/2,width,width*1.3],'#b70013')
for x,y in [(105,630),(1855,585),(315,1080),(1700,1020)]:p.ellipse([x,y,24,24],'#b70013')
p.save([46.0,48.0],'Transparent red painted accusation decal; apply over actual doorway material.')

# Common paper background and manifest; source evidence remains separate from the assets.
Image.new('RGBA',(2048,2048),rgba(PAPER)).save(ROOT/'paper_base.png')
manifest={'project':'R01_REFERENCE_REBUILD','generated_from_code':True,'source_images_embedded_in_output':False,'fonts':{'family':'Liberation Serif / Liberation Sans','license':'SIL Open Font License 1.1','license_file':'fonts/LIBERATION_LICENSE.txt','files':[v[0] for v in FONTS.values()],'modified_font_files':False,'vietnamese_glyph_coverage':'Checked every printed Unicode character against each selected font cmap.'},'paper_layout':{'canvas_px':[2048,2048],'width_over_height':1.0,'status':'Near-square working layout, inferred from oblique source views; physical paper aspect was not directly measurable. Refine the plane/UV and typography in matching camera, do not treat this as a surveyed dimension.','uv_orientation':'PNG top is masthead; apply normal UV orientation. Do not flip the texture to compensate for a back-facing mesh; fix mesh normal/UV instead.','source_photo_policy':'Blank photo slots must be filled with new production renders. No image cropped from competitor video is in these assets.'},'assets':META,'limitations':['Font family matches serif/sans role but is a licensed substitute, not an identification of the source font.','The paper and door paint layout needs in-scene comparison under the matching camera.','Blank photo slots are not final approved newspaper textures.','Reference frames in evidence/ are for comparison only and must not be packaged as new generated artwork.']}
(ROOT/'graphics_manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
# Review sheet generated from OUR plates only, no source imagery.
w=1800;cellw=600;cellh=720;sheet=Image.new('RGB',(w,cellh*2),'#32383b');d=ImageDraw.Draw(sheet)
for i,name in enumerate(['news_opening','news_baker','news_hero_headline','sign_newsroom','sign_festival_tomorrow','door_accusation']):
 im=Image.open(ROOT/(name+'.png')).convert('RGBA');im.thumbnail((560,620));x=(i%3)*cellw+(cellw-im.width)//2;y=(i//3)*cellh+70
 sheet.paste(im,(x,y),im);d.text(((i%3)*cellw+18,(i//3)*cellh+15),name,font=fnt('sans_bold',25),fill='white')
sheet.save(ROOT/'GRAPHICS_REVIEW.png')
print(json.dumps({'assets':len(META),'paper_variants':5,'main_pngs':['news_opening.png','news_baker.png','news_hero_headline.png'],'source_image_pixels_copied':False,'font_glyphs_ok':True},ensure_ascii=False))
