"""Make large numbered contact sheets. Small assets retain legible labels."""
import json,sys,math
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
root=Path(sys.argv[1]);records=json.loads((root/"results.json").read_text())
font=lambda s: ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",s)
page=Image.new("RGB",(2400,2900),"#e8edf3");draw=ImageDraw.Draw(page)
draw.text((32,28),"BO / Blender catalog — geometry & material evidence",font=font(40),fill="#192330")
draw.text((32,82),"Actual source meshes • Studio EEVEE • Pending visual acceptance",font=font(25),fill="#4b5563")
x,y,rh=32,140,0
for r in records:
    dims=r.get("dimensions",r.get("mesh_bounds",[0,0,0]));md=max(dims)
    cw,ch=(1120,1020) if md>=40 else (720,760) if md>=15 else (550,590)
    if r["code"].startswith("F"):cw,ch=1120,1000
    elif r["code"]=="T02":cw,ch=720,1020
    elif r["code"] in {"P01","T01","I01"}:cw,ch=740,760
    else:cw,ch=550,590
    if x+cw>2368:x=32;y+=rh+24;rh=0
    if y+ch>page.height:
        ext=Image.new("RGB",(2400,y+ch+60),"#e8edf3");ext.paste(page);page=ext;draw=ImageDraw.Draw(page)
    draw.rounded_rectangle((x,y,x+cw,y+ch),radius=15,fill="white")
    draw.text((x+16,y+12),r["code"]+"  "+r.get("name",r["id"])[:38],font=font(28),fill="#18212c")
    p=root/(r["code"]+"_34.png")
    if p.is_file():
        im=Image.open(p).convert("RGBA")
        bb=im.getchannel("A").getbbox()
        if bb: im=im.crop(bb)
        im.thumbnail((cw-30,ch-130));page.paste(im,(x+(cw-im.width)//2,y+55+(ch-130-im.height)//2),im)
    else:draw.text((x+20,y+100),"FAIL / no render",font=font(30),fill="#b91c1c")
    line=" x ".join("%.2f"%v for v in dims)+"  "+r.get("unit","stud")
    draw.text((x+16,y+ch-68),line,font=font(22),fill="#495361")
    draw.text((x+16,y+ch-38),"ID "+r["id"]+" | "+("rendered; QA pending" if p.is_file() else "FAIL"),font=font(18),fill="#495361")
    x+=cw+24;rh=max(rh,ch)
page.crop((0,0,2400,y+rh+32)).save(root/"catalog.jpg",quality=94)
