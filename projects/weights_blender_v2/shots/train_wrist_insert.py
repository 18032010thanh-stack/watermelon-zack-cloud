"""Editable shallow Blender geometry for the source wrist close insert.

Contours are authored from observed source proportions, not sampled image
textures. The camera-space assembly preserves the graphic silhouette while
the hinge, slab depth and layered fingers remain native editable geometry.
"""
import math
from assets import rig_helpers as H

def point(p,y=0):
    return ((p[0]-320)/160,y,(180-p[1])/160)

def smooth(points,steps=5):
    result=[];n=len(points)
    for i in range(n):
        a,b,c,d=[points[j%n] for j in (i-1,i,i+1,i+2)]
        for k in range(steps):
            t=k/steps
            result.append(tuple(.5*((2*b[j])+(-a[j]+c[j])*t+(2*a[j]-5*b[j]+4*c[j]-d[j])*t*t+(-a[j]+3*b[j]-3*c[j]+d[j])*t*t*t) for j in (0,1)))
    return result

def shape(name,pts,color,root,y=0,rounded=False,outline=0):
    pts=smooth(pts) if rounded else pts
    return H.patch(name,[point(p,y) for p in pts],H.material(name+' color',color),root,outline)

def line(name,pts,color,root,y=-.015,width=1):
    return H.stroke(name,[point(p,y) for p in pts],H.material(name+' color',color),root,width/160)

def build(parent):
    root=H.empty('Authored wrist close geometry',parent);root.rotation_euler.x=-math.pi/2
    skin='#faf6f6';shade='#b7afd2';ink='#29232d'
    arm=[(277,-600),(346,-600),(346,-30),(348,19),(352,51),(352,73),(342,112),(282,114),(275,87),(274,54),(276,12),(277,-30)]
    shape('Wrist upper forearm',arm,skin,root,rounded=True,outline=.008)
    shape('Wrist upper forearm lavender edge',[(330,-600),(346,-600),(346,-30),(348,19),(352,51),(352,73),(342,112),(319,112),(329,81),(333,46),(330,-30)],shade,root,-.005,True)
    # The hand is a curled pinch, with the index opening visible at left.
    hand=[(281,187),(346,188),(346,216),(341,244),(341,255),(349,267),(352,278),(347,291),(340,301),(329,307),(314,306),(300,308),(283,312),(274,309),(270,301),(270,288),(274,278),(279,273),(287,269),(294,269),(291,279),(285,286),(279,286),(276,279),(270,282),(263,290),(255,290),(249,285),(248,277),(252,268),(261,260),(265,245),(271,234),(277,221),(281,209)]
    shape('Wrist pinching hand silhouette',hand,skin,root,rounded=True,outline=.008)
    shape('Wrist hand lavender side',[(281,198),(345,195),(344,222),(340,245),(342,258),(349,272),(349,282),(342,296),(332,302),(322,304),(327,287),(325,268),(328,249),(325,231),(303,224),(281,219)],shade,root,-.006,True)
    shape('Index thumb opening',[(280,274),(285,270),(292,269),(293,275),(289,283),(283,285),(280,282)],'#8d86b0',root,-.011,True,outline=.005)
    line('Index opening folded crease',[(289,271),(286,278),(286,283)],ink,root,-.018,.75)
    for i,pts in enumerate([[(331,282),(331,294),(325,304)],[(340,278),(341,289),(335,300)],[(347,272),(348,280),(345,288)]]):
        line('Curled finger crease '+str(i),pts,ink,root,-.020,.8)
    # Gold strip curls behind the fist and broadens toward its lower end.
    shape('Bent gold strip outer',[(347,252),(359,261),(365,279),(373,307),(375,327),(369,360),(350,357),(354,333),(356,313),(352,287),(348,273),(342,263)],'#ac9f89',root,.02,True,outline=.008)
    shape('Gold strip pale reflected centre',[(356,265),(362,278),(369,309),(370,329),(360,340),(361,311)],'#c9bca2',root,.012,True)
    shape('Gold strip yellow end',[(360,327),(374,325),(369,360),(350,357)],'#cfac36',root,.005)
    shape('Gold strip violet reflected edge',[(351,273),(356,290),(361,315),(360,337),(355,343),(356,313)],'#7c7190',root,.003,True)
    # Thick rectangular steel cuff, with a real inset hinge and thin scratches.
    cuff=H.profile('Close cuff solid slab',[((x-320)/160,(180-y)/160) for x,y in [(249,109),(382,107),(388,111),(388,190),(383,195),(252,198),(247,194),(247,114)]],.095,H.material('Close cuff steel face','#65656a'),root,.012,.008)
    cuff.location.y=-.055
    shape('Close cuff left reflected panel',[(249,113),(274,112),(275,194),(251,194)],'#9c9b9d',root,-.110)
    shape('Close cuff right bevel',[(365,111),(385,112),(385,191),(366,193)],'#3e4050',root,-.111)
    shape('Close cuff narrow hinge plate',[(277,112),(289,111),(291,194),(278,195)],'#7d7d82',root,-.113)
    for top,bottom in ((114,135),(138,167),(171,192)):
        coords=[(279,top),(289,top-1),(290,bottom),(280,bottom+1)]
        hinge=H.profile('Close cuff hinge segment',[((x-320)/160,(180-y)/160) for x,y in coords],.020,H.material('Close hinge steel','#8b8a8e'),root,.003,.003)
        hinge.location.y=-.128
    for i,pts in enumerate([[(345,132),(357,120)],[(347,137),(353,130)],[(375,179),(381,182)],[(319,185),(326,184)]]):
        line('Close cuff etched wear '+str(i),pts,'#999b99',root,-.150,.55)
    colors=[];seen=set()
    for obj in root.children_recursive:
        if obj.type not in ('MESH','CURVE'):continue
        for mat in obj.data.materials:
            if mat.name in seen or mat.name in ('ink','Ink shell / transparent front faces'):continue
            seen.add(mat.name)
            for node in mat.node_tree.nodes:
                if node.bl_idname!='ShaderNodeEmission' or node.inputs['Color'].is_linked:continue
                inp=node.inputs['Color'];base=tuple(inp.default_value)
                if 'lavender' in mat.name:bronze='#929923'
                elif 'forearm' in mat.name or 'hand silhouette' in mat.name:bronze='#aab17d'
                elif 'reflected panel' in mat.name:bronze='#8b803c'
                elif 'right bevel' in mat.name:bronze='#171b11'
                elif 'steel' in mat.name or 'hinge' in mat.name:bronze='#574d17'
                elif 'etched' in mat.name:bronze='#8d8341'
                elif 'opening' in mat.name:bronze='#747329'
                else:bronze='#383b22'
                colors.append((inp,base,H.rgba(bronze)))
    return {'root':root,'colors':colors,'strip_objects':[o for o in root.children_recursive if 'gold strip' in o.name.lower()]}

def set_bronze(wrist,enabled):
    for inp,normal,bronze in wrist['colors']:inp.default_value=bronze if enabled else normal
    for obj in wrist['strip_objects']:obj.hide_render=enabled

def background(parent):
    root=H.empty('Wrist distant stadium geometry',parent);root.rotation_euler.x=-math.pi/2
    shape('Wrist distant brick plane',[(-300,-200),(940,-200),(940,400),(-300,400)],'#5e4c59',root)
    shape('Wrist distant blue windows',[(380,-100),(800,-100),(800,290),(380,290)],'#40506c',root,-.01)
    shape('Wrist distant board yellow',[(233,83),(478,82),(478,218),(233,219)],'#9d7724',root,-.02)
    shape('Wrist distant board inset',[(251,98),(461,98),(461,208),(251,208)],'#af8227',root,-.03)
    shape('Wrist distant blue left',[(8,120),(199,120),(199,289),(8,289)],'#62627e',root,-.01)
    shape('Wrist grey track rim',[(-200,277),(840,277),(840,302),(-200,302)],'#88796d',root,-.04)
    shape('Wrist field green',[(-300,302),(940,302),(940,520),(-300,520)],'#4c7848',root,-.05)
    return root

def place(root,camera,depth=2,scale=1,offset=(0,0)):
    root.location=(offset[0],offset[1],-depth)
    s=depth*camera.data.sensor_width/(camera.data.lens*4)*scale
    root.scale=(s,s,s)

