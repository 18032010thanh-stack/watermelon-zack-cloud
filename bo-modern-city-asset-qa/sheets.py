import pathlib,sys,json
from PIL import Image,ImageDraw,ImageFont
out=pathlib.Path(sys.argv[1]);rs=json.loads((out/"native-interior-qa.json").read_text())
font=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",20)
small=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",16)
for start in range(0,len(rs),9):
    items=rs[start:start+9];sheet=Image.new("RGB",(1500,((len(items)+2)//3)*510+45),(24,28,34));d=ImageDraw.Draw(sheet);d.text((10,8),"MODERN CITY | NATIVE INTERIOR | REAL RENDER, QA PENDING",font=font,fill="white")
    for i,r in enumerate(items):
        x=i%3*500;y=i//3*510+45
        if r.get("image"):
            im=Image.open(out/r["image"]).convert("RGB");im.thumbnail((490,445));sheet.paste(im,(x+(500-im.width)//2,y))
        else:d.text((x+10,y+20),"HOLD render unavailable",font=font,fill="orange")
        d.text((x+10,y+447),r["id"]+" "+r["name"][:43],font=small,fill="white")
        d.text((x+10,y+470),str(r.get("triangles","?"))+" tris | HOLD pending visual/role QA",font=small,fill="white")
    sheet.save(out/f"native-interior-{start//9+1:02}.jpg",quality=94)
