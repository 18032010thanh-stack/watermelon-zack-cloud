"""Four authored production stills for BUILD WHAT HOLDS.

Only poses at the four approval moments exist here. This is not a claim that
the 42-second animation has already been authored or approved for rendering.
"""
import math
from canvas import Canvas
from world import build_world

INK='#081923'; IVORY='#f3eee0'; SHADOW='#9bb6bc'; AMBER='#f2a140'
TIMELINE={1:24,0:90,2:840,3:1170}
NAMES={1:'The false shortcut',0:'What actually holds',2:'Build the brace',3:'Make a way for someone else'}

def limb(c,points,width,fill,layer):
    c.line(points,INK,width+7,layer=layer)
    c.line(points,fill,width,layer=layer+.01)
    # A narrow continuous edge reads as rim light, rather than a broad glow.
    c.line([(x-2,y-1.5) for x,y in points], '#d4e9df',1.4,layer=layer+.02,opacity=.35)

def hand(c,p,layer,fill=IVORY,angle=0,grip=False,scale=1):
    c.ellipse(*p,12*scale,10*scale,fill,INK,2.3*scale,layer=layer,angle=angle)
    if grip:
        for i in (-1,0,1):
            x=p[0]+i*4*scale
            c.line([(x,p[1]-2*scale),(x+2*scale,p[1]+4*scale)],'#788d8c',1.2*scale,layer=layer+.03)

def scarf(c,neck,layer,scale=1,direction=-1,helper=False):
    x,y=neck;s=scale;d=direction
    base='#648f9c' if helper else '#e58230'
    hi='#a2c4ca' if helper else '#ffc36a'
    pts=[(x-9*s,y-5*s),(x+d*45*s,y-15*s),(x+d*86*s,y-40*s),
         (x+d*122*s,y-26*s),(x+d*99*s,y-8*s),(x+d*56*s,y+3*s),(x+10*s,y+8*s)]
    c.polygon(pts,base,INK,2.2*s,layer=layer)
    c.line([(x+d*25*s,y-6*s),(x+d*65*s,y-17*s),(x+d*96*s,y-27*s)],hi,3*s,layer=layer+.03)
    c.polygon([(x+d*55*s,y-3*s),(x+d*80*s,y+10*s),(x+d*115*s,y+4*s),(x+d*86*s,y+20*s),(x+d*51*s,y+7*s)],base,INK,1.8*s,layer=layer-.02)
    c.ellipse(x,y+2*s,18*s,9*s,base,INK,2*s,layer=layer+1)
    c.line([(x-11*s,y+1*s),(x+11*s,y-1*s)],hi,2*s,layer=layer+1.1)

def figure(c,p,layer=750,helper=False,scale=1,scarf_direction=-1,grips=()):
    fill='#bed3d3' if helper else IVORY
    far='#71949e' if helper else SHADOW
    head=p['head'];neck=p['neck'];hip=p['hip'];s=scale
    # Contact shadows are drawn only for planted poses, never for a fall.
    if p.get('planted'):
        for foot in (p['far_leg'][-1],p['near_leg'][-1]):
            c.ellipse(foot[0],foot[1]+7*s,34*s,8*s,'#0b1f2a',layer=650,opacity=.32)
    limb(c,p['far_leg'],18*s,far,layer)
    limb(c,p['far_arm'],17*s,far,layer+2)
    for limbname in ('far_leg','near_leg'):
        q=p[limbname][-1]
        if limbname=='far_leg':
            c.ellipse(q[0]+6*s,q[1],20*s,8.5*s,far,INK,2.8*s,layer=layer+1)
    # A gently tapered torso, with no borrowed facial/garment asset.
    shoulder=((p['far_arm'][0][0]+p['near_arm'][0][0])/2,(p['far_arm'][0][1]+p['near_arm'][0][1])/2)
    limb(c,[neck,shoulder,hip],25*s,fill,layer+6)
    c.line([(shoulder[0]+6*s,shoulder[1]+8*s),(hip[0]+7*s,hip[1]-12*s)],'#d8b373' if not helper else '#789aa6',2*s,layer=layer+6.1,opacity=.55)
    limb(c,p['near_leg'],22*s,fill,layer+8)
    foot=p['near_leg'][-1]
    c.ellipse(foot[0]+7*s,foot[1],23*s,9*s,fill,INK,3*s,layer=layer+9)
    # Small utility belt is part of the original character silhouette.
    bx,by=hip[0],hip[1]-12*s
    c.line([(bx-15*s,by),(bx+14*s,by-1*s)],'#22343b',11*s,layer=layer+11)
    c.rect(bx-8*s,by-7*s,15*s,12*s,'#bc8645',INK,1.8*s,layer=layer+11.1)
    c.rect(bx-5*s,by-4*s,9*s,6*s,'#31404a',layer=layer+11.2)
    if not helper:
        c.polygon([(bx-22*s,by-4*s),(bx-12*s,by-5*s),(bx-10*s,by+22*s),(bx-23*s,by+23*s)],'#455057',INK,2*s,layer=layer+11.3)
    scarf(c,neck,layer+12,s,scarf_direction,helper)
    limb(c,p['near_arm'],20*s,fill,layer+15)
    for name,off,col in [('far_arm',3,far),('near_arm',16,fill)]:
        hand(c,p[name][-1],layer+off,fill=col,grip=name in grips,scale=s)
    # Off-white circle with a subtle cel shadow and two thin lit edges.
    r=p.get('radius',32*s)
    c.circle(*head,r,fill,INK,4*s,layer=layer+18)
    pts=[(head[0]+math.cos(t)*r*.96,head[1]+math.sin(t)*r*.96) for t in [(-.9+i*2.2/18) for i in range(19)]]
    pts += [(head[0]+r*.57,head[1]+r*.56),(head[0]+r*.74,head[1]-r*.26)]
    c.polygon(pts,'#b5c6c3' if not helper else '#91b2bb',layer=layer+18.1,opacity=.30)
    c.line([(head[0]-r*.63,head[1]-r*.66),(head[0]-r*.82,head[1]-r*.37)],'#ffffff',1.8*s,layer=layer+18.2,opacity=.8)

def distant_waiter(c,scene_id):
    if scene_id==1:
        head=(180,1200);hip=(180,1285);feet=[(170,1355),(198,1348)]
    else:
        head=(250,1054);hip=(255,1145);feet=[(245,1215),(273,1208)]
    x,y=head
    p={'head':head,'neck':(x,y+26),'hip':hip,'planted':True,
       'far_arm':[(x-8,y+37),(x-26,y+70),(x-19,y+98)],
       'near_arm':[(x+8,y+37),(x+27,y+67),(x+18,y+94)],
       'far_leg':[hip,(hip[0]-16,hip[1]+36),feet[0]],
       'near_leg':[hip,(hip[0]+17,hip[1]+31),feet[1]]}
    figure(c,p,layer=620,helper=True,scale=.70,scarf_direction=-1)

def build_scene(scene_id):
    if type(scene_id) is not int or scene_id not in (0,1,2,3):
        raise ValueError('Only the four approved preview scenes are available')
    camera={'zoom':1.28,'cx':610,'cy':1150,'dx':-30,'dy':-125} if scene_id==2 else {}
    c=Canvas(camera=camera);a=build_world(c,scene_id)
    if scene_id==0:
        distant_waiter(c,scene_id)
        p={'head':(640,1250),'neck':(638,1293),'hip':(600,1380),
           'far_arm':[(649,1310),(709,1340),(716,1299)],
           'near_arm':[(634,1306),(608,1223),a['hand_contact']],
           'far_leg':[(606,1381),(684,1407),(705,1465)],
           'near_leg':[(594,1380),(535,1440),(570,1510)]}
        figure(c,p,grips=('near_arm',),scarf_direction=-1)
        # Fingers wrap the same torn steel lip, with a tiny reflected edge.
        c.line([(590,1144),(598,1138),(608,1142)],'#ffd6a0',2,layer=780)
    elif scene_id==1:
        distant_waiter(c,scene_id)
        c.polygon([(558,709),(756,709),(771,773),(543,773)],'#542a4a','#fa8db3',2.2,layer=610,opacity=.76)
        c.text(657,743,'SKIP',37,'#ffe4ed',layer=612,stroke='#5b294a',stroke_width=1.1)
        c.line([(781,730),(800,741),(780,753)],'#ff92b5',3,layer=612)
        p={'head':(610,850),'neck':(608,892),'hip':(600,1000),
           'far_arm':[(596,910),(538,950),(500,920)],
           'near_arm':[(623,910),(702,940),(727,892)],
           'far_leg':[(592,1000),(544,1018),(528,1068)],
           'near_leg':[(609,999),(649,1056),a['foot_contact']]}
        figure(c,p,scarf_direction=-1)
        c.glow(640,1134,90,'#fa6f9c',.12,layer=742)
        c.line([(638,1145),(625,1162)],'#ffe0eb',2,layer=780,opacity=.8)
    elif scene_id==2:
        # One knee and the opposite planted foot carry the load. A lower hip
        # and forward torso distinguish this repair pose from a walking lunge.
        c.ellipse(548,1271,31,7,'#0b1f2a',layer=650,opacity=.38)
        p={'head':(500,1100),'neck':(497,1142),'hip':(461,1220),'planted':True,
           'far_arm':[(484,1150),(548,1197),(642,1190)],
           'near_arm':[(506,1152),(568,1130),(632,1167)],
           'far_leg':[(469,1220),(548,1265),(495,1290)],
           'near_leg':[(455,1221),(402,1228),(410,1295)]}
        figure(c,p,grips=('far_arm','near_arm'),scarf_direction=-1)
        # A short ratchet links the visible hand with the actual joint bolt.
        c.line([(632,1167),a['repair_contact']],'#071923',11,layer=779)
        c.line([(632,1167),a['repair_contact']],'#c9d6cc',6,layer=779.1)
        c.circle(*a['repair_contact'],10,'#8aaba9','#112b32',2,layer=779.2)
        c.circle(*a['repair_contact'],5,'#e7b86d',layer=779.3)
        hand(c,(632,1167),780,grip=True)
        c.line([(630,1160),(635,1159)],'#fff0c5',1.4,layer=781)
    else:
        b=a['secondary'];p2={'head':b['head'],'neck':(428,1117),'hip':b['hip'],'planted':True,
           'far_arm':[(414,1138),(382,1168),(380,1198)],
           'near_arm':[(443,1139),(509,1132),b['hand_contact']],
           'far_leg':[(415,1197),(396,1243),b['feet'][0]],
           'near_leg':[(424,1197),(454,1229),b['feet'][1]],'radius':29}
        figure(c,p2,layer=700,helper=True,scale=.91,scarf_direction=-1,grips=('near_arm',))
        p={'head':(690,900),'neck':(683,942),'hip':(702,1055),'planted':True,
           'far_arm':[(691,962),(742,1004),(744,1031)],
           'near_arm':[(673,963),(622,1038),a['help_hand']],
           'far_leg':[(706,1055),(751,1097),(750,1148)],
           'near_leg':[(695,1054),(674,1118),(690,1170)]}
        figure(c,p,grips=('near_arm',),scarf_direction=-1)
        hand(c,a['help_hand'],785,grip=True)
        c.text(540,1570,'BUILD',51,'#f7e7c2',layer=1100,stroke='#173140',stroke_width=.6)
        c.text(540,1640,'WHAT HOLDS',42,'#f7e7c2',layer=1100,stroke='#173140',stroke_width=.6)
        c.line([(405,1690),(675,1690)],'#e5ae66',2,layer=1100,opacity=.8)
    a.update({'planned_source_frame':TIMELINE[scene_id],'planned_seconds':TIMELINE[scene_id]/30,'shot_title':NAMES[scene_id],'camera':camera,
              'full_animation_authored':False,'full_render_authorized':False,'reference_video_pixels_used':False})
    return c,a
