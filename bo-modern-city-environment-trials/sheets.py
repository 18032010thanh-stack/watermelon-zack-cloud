import sys,pathlib,json
from PIL import Image,ImageDraw,ImageFont
out=pathlib.Path(sys.argv[1]);font=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",22)
def sheet(files,title,name):
    ims=[Image.open(out/(f+".png")).convert("RGB") for f in files]
    for i in ims:i.thumbnail((680,900))
    w=1400;h=max(i.height for i in ims)+85;im=Image.new("RGB",(w,h),(26,29,34));d=ImageDraw.Draw(im);d.text((10,6),title,font=font,fill="white")
    for k,(f,i) in enumerate(zip(files,ims)):im.paste(i,(k*700+(700-i.width)//2,45));d.text((k*700+8,h-33),f,font=font,fill="white")
    im.save(out/name,quality=94)
sheet(["A_park_street","B_park_street"],"Native park | original vs uniform scale 0.8","PARK_STREET_AB.jpg")
sheet(["A_park_high","B_park_high"],"Native park | same elevated camera","PARK_HIGH_AB.jpg")
sheet(["B19_exterior_window","B19_inside_room"],"Existing B19 | window and interior","B19_EXISTING_1.jpg")
sheet(["B19_inside_counter","B19_inside_counter_fill"],"Existing B19 | counter, daylight vs temporary fill","B19_EXISTING_2.jpg")
