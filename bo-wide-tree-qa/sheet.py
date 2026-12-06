import json,sys
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
root=Path(sys.argv[1]);records=json.loads((root/"results.json").read_text())
font=lambda s:ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",s)
W=2400;H=150+900*max(1,len(records));page=Image.new("RGB",(W,H),"#e8edf3");draw=ImageDraw.Draw(page)
draw.text((35,30),"BO / Broad canopy / lightweight tree candidates",font=font(50),fill="#172332")
draw.text((35,95),"Blender source geometry • no town placement • visual approval pending",font=font(27),fill="#415165")
for i,r in enumerate(records):
    y=150+900*i;draw.rounded_rectangle((25,y,W-25,y+870),radius=15,fill="white")
    draw.text((50,y+15),r["code"]+"  "+r.get("name",r["id"])[:75],font=font(38),fill="#172332")
    dims=r.get("mesh_bounds",[0,0,0])
    draw.text((50,y+65),f"Source XYZ: {dims[0]:.2f} / {dims[1]:.2f} / {dims[2]:.2f} | Triangles: {r.get('triangles',0):,} | W/H: {r.get('width_height_ratio','?')}",font=font(24),fill="#415165")
    draw.text((50,y+100),f"Proposed height: {r.get('proposed_height_m','?')} m | Width at proposed height: {r.get('proposed_width_m','?')} m | Unscaled source views",font=font(24),fill="#415165")
    for k,view in enumerate(("34","front","side")):
        x=40+780*k;draw.text((x+15,y+155),view,font=font(25),fill="#415165")
        p=root/(r["code"]+"_"+view+".png")
        if p.exists():
            im=Image.open(p).convert("RGBA");im.thumbnail((755,690));page.paste(im,(x+(755-im.width)//2,y+180+(680-im.height)//2),im)
        else:draw.text((x+20,y+280),"No render / HOLD",font=font(30),fill="#b91c1c")
page.save(root/"catalog.jpg",quality=94)
