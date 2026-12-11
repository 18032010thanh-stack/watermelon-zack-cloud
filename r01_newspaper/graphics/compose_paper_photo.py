"""Place a new production render in the paper's blank photo area.
Usage: python compose_paper_photo.py news_baker new_portrait.png completed_page.png
"""
import json,sys
from pathlib import Path
from PIL import Image,ImageOps
root=Path(__file__).resolve().parent
if len(sys.argv)!=4:raise SystemExit(__doc__)
name,photo,out=sys.argv[1:]
manifest=json.loads((root/'graphics_manifest.json').read_text())
entry=next(x for x in manifest['assets'] if x['asset_id']==name)
if not entry['photo_slot']:raise SystemExit('This asset has no photo slot.')
x,y,w,h=entry['photo_slot']['rect_px']
page=Image.open(root/entry['files']['png']).convert('RGBA')
shot=Image.open(photo).convert('RGBA');shot=ImageOps.fit(shot,(w,h),Image.Resampling.LANCZOS,centering=(.5,.5))
page.alpha_composite(shot,(x,y));page.alpha_composite(Image.open(root/entry['files']['ink']).convert('RGBA'))
Path(out).parent.mkdir(parents=True,exist_ok=True);page.save(out)
print(out)
