"""Exact approved Kay V5 geometry functions, with new episode title only."""
import bpy
from kay_mascot.render import rect,mesh,label,build_pose,POSES,WHITE,ORANGE,KGRAY,W,H

def build_brand(title='THE COLLAPSE'):
    before=set(bpy.data.objects)
    p=POSES[4]
    # Exact same dimensions and nearly identical palette to prior approved header.
    # Original top micro-caption removed, orange punctuation removed.
    # The orange separator is retained.
    rect('Background',0,0,W,H,'#101115',0)
    for i in range(H):
        c=round(10+8*(1-i/H));rect('BackgroundGradient',0,i,W,1,'#%02x%02x%02x'%(c,c+1,c+4),.1)
    rect('BottomRule',0,0,W,2,'#2A2D35',.2)
    rect('OrangeRule',30,29,6,153,ORANGE,.3)
    # Preserve main/subtitle, no "MINDSET TEST 01".
    label('MainTitle',title,53,91,56,ORANGE,1,maxw=560)
    label('Subtitle','4 MINDSETS. 1 THREAT.',55,43,26,'#EDEDF0',1,maxw=380)
    label('ChannelWordmark','Kay',956,164,35,WHITE,1,align='CENTER',maxw=105)
    # K is a graphic seat. The hip is just above the top of its vertical stem.
    # Mesh construction yields exact contact and is not an image texture.
    kx=926; ky=10; kh=67; stem=15
    rect('K_stem',kx,ky,stem,kh,KGRAY,1)
    mesh('K_upper',[(kx+stem,ky+kh*.48),(kx+42,ky+kh),(kx+62,ky+kh),(kx+stem+12,ky+kh*.53),(kx+stem,ky+kh*.33)],[(0,1,2,3,4)],KGRAY,1)
    mesh('K_lower',[(kx+stem,ky+kh*.5),(kx+stem+13,ky+kh*.53),(kx+64,ky),(kx+44,ky),(kx+stem,ky+kh*.31)],[(0,1,2,3,4)],KGRAY,1)
    joints=build_pose(p,kx+stem/2,ky+kh+3.7)
    for ob in set(bpy.data.objects)-before:
        ob.location.y+=1920-H
        ob.location.z+=120
    return joints
