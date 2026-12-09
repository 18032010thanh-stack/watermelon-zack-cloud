import pathlib,sys,json
from PIL import Image,ImageDraw,ImageFont
out=pathlib.Path(sys.argv[1]);records=json.loads((out/"catalog-index.json").read_text())
font="/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
f=ImageFont.truetype(font,22);small=ImageFont.truetype(font,16)
for n in range(0,len(records),12):
    rows=records[n:n+12];sheet=Image.new("RGB",(1600,((len(rows)+2)//3)*510+60),(25,29,35));d=ImageDraw.Draw(sheet)
    d.text((20,18),f"MODERN CITY — REAL BLENDER CATALOG | {n//12+1} | Representative only",font=f,fill="white")
    for i,j in enumerate(rows):
        x=(i%3)*530+10;y=(i//3)*510+55
        d.rectangle((x,y,x+510,y+500),fill=(44,48,54))
        if j.get("image"):
            im=Image.open(out/j["image"]).convert("RGB");im.thumbnail((500,420));sheet.paste(im,(x+(510-im.width)//2,y))
        else:d.text((x+10,y+30),"HOLD — render unavailable",font=f,fill="orange")
        d.text((x+10,y+425),j["id"]+" | "+j["category"],font=small,fill="white")
        d.text((x+10,y+450),j["name"][:51],font=small,fill="white")
        d.text((x+10,y+475),j["kind"]+" | "+j["status"][:35],font=small,fill="#b5c4ce")
    sheet.save(out/f"catalog-page-{n//12+1:02}.jpg",quality=93)
