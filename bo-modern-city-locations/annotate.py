import json,pathlib,sys
from PIL import Image,ImageDraw,ImageFont
out=pathlib.Path(sys.argv[1]);im=Image.open(out/"00_map_top.png").convert("RGB");d=ImageDraw.Draw(im)
font="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf";f=ImageFont.truetype(font,19);small=ImageFont.truetype(font,13)
for l in json.loads((out/"map-labels.json").read_text()):
    x,y=l["xy"];x*=im.width;y*=im.height
    if not (0<=x<im.width and 0<=y<im.height):continue
    col={"building":"#d8e2eb","junction":"#ffe36a"}.get(l["kind"],"#86f1bd")
    ff=small if l["kind"]=="building" else f
    d.text((x,y),l["id"],anchor="mm",font=ff,fill=col,stroke_width=2,stroke_fill="#151515")
im.save(out/"LOCATION_MAP_ANNOTATED.jpg",quality=96)
rows=[r for r in json.loads((out/"render-index.json").read_text()) if r["name"]!="00_map_top"]
for i in range(0,len(rows),6):
    items=rows[i:i+6];sheet=Image.new("RGB",(1600,((len(items)+1)//2)*540),(25,29,35));d=ImageDraw.Draw(sheet)
    for n,r in enumerate(items):
        x=(n%2)*800;y=(n//2)*540
        img=Image.open(out/(r["name"]+".png")).convert("RGB");img.thumbnail((790,500));sheet.paste(img,(x+(800-img.width)//2,y))
        d.text((x+12,y+505),r["name"]+" | "+str(r["seconds"])+"s",font=f,fill="white")
    sheet.save(out/f"location-page-{i//6+1:02}.jpg",quality=94)
