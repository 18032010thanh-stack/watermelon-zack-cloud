"""Draw the non-legible column texture for the F0831 newspaper reverse.

This story-specific print plate is constructed from column/rule geometry. It
contains no reference-video pixels and no generated photograph or new headline.
Only the F0831 prop opts into this reverse face.
"""
from pathlib import Path
import json
from PIL import Image, ImageDraw

ROOT=Path(__file__).resolve().parent
W,H=2048,1506
paper='#f7f3e8';ink='#514d43'
image=Image.new('RGB',(W,H),paper);draw=ImageDraw.Draw(image)
margin=84;gap=66;columns=4
width=(W-2*margin-(columns-1)*gap)//columns
for col in range(columns):
    x=margin+col*(width+gap)
    for row in range(65):
        y=93+row*20
        end=width if row%11!=10 else int(width*(.43+.09*(col%3)))
        draw.rectangle((x,y,x+end,y+5),fill=ink)
    if col<columns-1:
        rule=x+width+gap//2
        draw.line((rule,78,rule,H-78),fill='#b3ad9d',width=2)
out=ROOT/'news_text_reverse.png';image.save(out)
(ROOT/'news_text_reverse_manifest.json').write_text(json.dumps({
    'file':out.name,'size':[W,H],'source':'Project-generated print-column geometry',
    'purpose':'F0831 reverse face, opt-in only','source_video_pixels_used':False,
    'readable_story_text':False,'author_assets_modified':False,
},ensure_ascii=False,indent=2)+'\n')
print(out)
