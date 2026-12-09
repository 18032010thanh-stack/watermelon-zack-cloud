"""Assemble labeled review sheets from actual immutable PNG tiles."""
from pathlib import Path
import sys
from PIL import Image, ImageDraw, ImageFont

root=Path(sys.argv[1])
group=sys.argv[2]
tiles=sorted(root.glob("*.png"))
expected=dict(furniture=18,equipment=15,environment=7,layouts=6)
assert len(tiles)==expected[group], (group,len(tiles))
cols=5 if group in ("furniture","equipment") else 4 if group=="environment" else 3
tile=384
margin=18
legend=47
rows=(len(tiles)+cols-1)//cols
header=80
width=margin+cols*(tile+margin)
height=header+rows*(tile+legend+margin)
out=Image.new("RGB",(width,height),"#152028")
draw=ImageDraw.Draw(out)
bold="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
regular="/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
titles={
    "furniture":"Nội thất rời · 18 mẫu",
    "equipment":"Thiết bị và vật chứng · 15 mẫu",
    "environment":"Đạo cụ hiện trường · 7 mẫu",
    "layouts":"Bố trí · 4 phòng ngủ, bếp và phòng khách",
}
draw.text((margin,20),titles[group],font=ImageFont.truetype(bold,32),fill="#f5f1e5")
for i,path in enumerate(tiles):
    with Image.open(path) as src:
        assert src.size==(tile,tile)
        x=margin+(i%cols)*(tile+margin)
        y=header+(i//cols)*(tile+legend+margin)
        out.paste(src.convert("RGB"),(x,y))
        draw.text((x+4,y+tile+7),path.stem,font=ImageFont.truetype(regular,22),fill="#dbe2e5")
out.save(root/("REVIEW_"+group+".jpg"),quality=94,subsampling=0)
print(f"{group}: {len(tiles)} actual renders | sheet {width}x{height}")
