"""Authored vector props for Discipline Stair; every state is a function of source frame.

All geometry uses the source 1080x1920 coordinate system.  Props are registered to
a fixed staircase step at their contact frame, then use explicit breakup curves.
No input-video pixels are used as rendered textures.
"""
import math
from canvas import TransformCanvas, mix

INK = "#100E14"
WOOD = "#66412B"
PROP_LAYER = 40
EVENTS = {
    "door": {"appear":12, "hit":85, "end":92, "width":200},
    "tv": {"appear":102, "hit":149, "end":184, "width":260},
    "phone": {"appear":378, "hit":396, "end":435, "width":150},
    "burger": {"appear":432, "hit":480, "end":528, "width":220},
    "slot": {"appear":684, "hit":736, "end":813, "width":180},
    "drinks": {"appear":774, "hit":822, "end":865, "width":200},
    "bed": {"appear":858, "hit":888, "end":947, "width":320},
}

class PropFitCanvas(TransformCanvas):
    """Fit authored local silhouettes independently in x/y; keep strokes legible."""
    def __init__(self,parent,sx=1.0,sy=1.0):
        super().__init__(parent)
        self.sx=float(sx);self.sy=float(sy)
        self.stroke_scale=math.sqrt(self.sx*self.sy)
    def p(self,p):
        return (p[0]*self.sx,p[1]*self.sy)
    def polygon(self,points,fill,stroke=None,width=1,layer=0,opacity=1):
        self.parent.polygon([self.p(p) for p in points],fill,stroke,
                            width*self.stroke_scale,layer,opacity)
    def line(self,points,color,width,layer=0,opacity=1):
        self.parent.line([self.p(p) for p in points],color,
                         width*self.stroke_scale,layer,opacity)
    def ellipse(self,x,y,rx,ry,fill,stroke=None,width=1,layer=0,opacity=1,angle=0):
        ca,sa=math.cos(angle),math.sin(angle)
        steps=max(24,min(80,int(max(rx,ry)*1.5)))
        pts=[]
        for i in range(steps):
            a=i*math.tau/steps;u,v=rx*math.cos(a),ry*math.sin(a)
            pts.append((x+u*ca-v*sa,y+u*sa+v*ca))
        self.polygon(pts,fill,stroke,width,layer,opacity)
    def circle(self,x,y,r,fill,stroke=None,width=1,layer=0,opacity=1):
        self.ellipse(x,y,r,r,fill,stroke,width,layer,opacity)
    def text(self,x,y,text,size,color,layer=0,anchor='center',stroke=None,stroke_width=0,opacity=1,**kw):
        x,y=self.p((x,y))
        self.parent.text(x,y,text,size*self.stroke_scale,color,layer,anchor,
                         stroke,stroke_width*self.stroke_scale,opacity,
                         angle=kw.get('angle',0))
    def glow(self,x,y,radius,color,intensity=.3,layer=0):
        x,y=self.p((x,y))
        self.parent.glow(x,y,radius*self.stroke_scale,color,intensity,layer)

def _key_value(frame,keys):
    if frame<=keys[0][0]:return keys[0][1]
    for (f0,v0),(f1,v1) in zip(keys,keys[1:]):
        if frame<=f1:return v0+(v1-v0)*ease((frame-f0)/(f1-f0))
    return keys[-1][1]

def clamp(x, lo=0.0, hi=1.0):
    return min(hi, max(lo, x))

def ease(x):
    x = clamp(x)
    return x*x*(3-2*x)

def noise(i):
    return (math.sin(i * 12.9898 + 78.233) * 43758.5453) % 1.0

def rr(c, x, y, w, h, radius, fill, stroke=INK, width=2, layer=0, opacity=1):
    r = min(radius, w/2, h/2)
    pts = []
    for cx, cy, a0 in [(x+w-r,y+r,-math.pi/2), (x+w-r,y+h-r,0),
                       (x+r,y+h-r,math.pi/2), (x+r,y+r,math.pi)]:
        for i in range(7):
            a = a0 + i * math.pi / 12
            pts.append((cx+r*math.cos(a),cy+r*math.sin(a)))
    c.polygon(pts,fill,stroke,width,layer,opacity)

def gradient_rect(c,x,y,w,h,top,bottom,steps=12,layer=0,opacity=1):
    for i in range(steps):
        c.rect(x,y+h*i/steps,w,h/steps+.4,mix(top,bottom,i/max(1,steps-1)),
               layer=layer+i*.0001,opacity=opacity)

def outlined_line(c,points,fill,width,layer=0,outline=2.5,opacity=1):
    c.line(points,INK,width+2*outline,layer,opacity)
    c.line(points,fill,width,layer+.01,opacity)

def heart(c,x,y,size,color,layer=0,opacity=1):
    # Parametric heart with no font/icon dependency.
    pts=[]
    for i in range(40):
        a=2*math.pi*i/40
        u=16*math.sin(a)**3
        v=13*math.cos(a)-5*math.cos(2*a)-2*math.cos(3*a)-math.cos(4*a)
        pts.append((x+size*u/18,y-size*v/18))
    c.polygon(pts,color,layer=layer,opacity=opacity)

def star(c,x,y,r,color,layer=0,opacity=1):
    pts=[]
    for i in range(8):
        a=i*math.pi/4;d=r if i%2==0 else r*.2
        pts.append((x+math.cos(a)*d,y+math.sin(a)*d))
    c.polygon(pts,color,layer=layer,opacity=opacity)

def party_figure(c,x,y,h,phase,color,layer=0):
    head_r=h*.105
    c.circle(x,y-h*.83,head_r,color,layer=layer+.1)
    body=[(x,y-h*.7),(x+math.sin(phase)*h*.04,y-h*.42)]
    c.line(body,color,h*.08,layer)
    c.line([(x,y-h*.66),(x-h*.15,y-h*.55),(x-h*.23,y-h*(.72+.08*math.sin(phase)))],color,h*.065,layer)
    c.line([(x,y-h*.66),(x+h*.14,y-h*.8),(x+h*.23,y-h*(.98+.03*math.cos(phase)))],color,h*.065,layer)
    c.line([(x+math.sin(phase)*h*.04,y-h*.42),(x-h*.13,y-h*.17),(x-h*.18,y)],color,h*.08,layer)
    c.line([(x+math.sin(phase)*h*.04,y-h*.42),(x+h*.10,y-h*.18),(x+h*.19,y)],color,h*.08,layer)

def draw_door(c,frame,closed=0):
    # Opening is 184x406; the open panel extends to the left around its hinge.
    w,h=184,410
    c.polygon([(-106,-432),(96,-432),(110,-419),(110,8),(96,18),(-106,4)],
              "#38251F",INK,3,0)
    gradient_rect(c,-91,-407,173,396,"#241446","#AE3D9A",18,.1)
    # Controlled moving spot beams remain inside the party opening.
    pulse=.5+.5*math.sin(frame*.09)
    c.polygon([(-60,-407),(-30,-407),(64,-11),(17,-11)],"#9D69C6",layer=.15,opacity=.30)
    c.polygon([(35,-407),(62,-407),(-79,-11),(-57,-11)],"#6981CB",layer=.16,opacity=.48)
    c.polygon([(-8,-407),(3,-407),(80,-11),(52,-11)],"#D24BAF",layer=.17,opacity=.40)
    for i in range(18):
        x=-78+noise(i+4)*143
        y=-388+noise(i+78)*354
        c.ellipse(x,y,1.2,2.8,"#FFF4F7",layer=.2,opacity=.25+.5*noise(i+23),angle=.3)
    # Disco ball and suspension.
    c.line([(0,-407),(0,-369)],"#B6AFC6",1.5,.22)
    c.ellipse(0,-353,12,16,"#DAD9ED","#827794",1.4,.23)
    for a in [-.7,-.3,.3,.7]:
        c.ellipse(0,-353,abs(a)*11,15,"#CBCBE7","#8C809F",.65,.24,opacity=.45)
    for yy in [-362,-353,-344]:
        c.line([(-10,yy),(10,yy)],"#827C9B",.7,.25)
    party_figure(c,-47,-11,189,frame*.06,"#DEB6EE",.4)
    party_figure(c,13,-11,172,frame*.07+1,"#F0C5F7",.5)
    party_figure(c,59,-11,160,frame*.06+2,"#AD79CE",.32)
    # Recess and physical frame.
    c.rect(-107,-432,202,25,"#69452F",INK,2,.8)
    c.rect(-107,-407,17,411,"#5E3C28",INK,2,.81)
    c.rect(82,-407,15,421,"#6D4732",INK,2,.82)
    c.line([(-91,-407),(-91,-10),(82,-10)],"#B77C52",1,.83)
    c.line([(-99,-412),(-99,-32)], "#DCB478", 2.2, .84, opacity=.74)
    c.line([(88,-415),(88,-21)], "#D49E66", 2.2, .84, opacity=.74)
    for y in (-391,-212,-23):
        c.circle(-98,y,2.8,"#EAD19F","#705134",.8,.86)
        c.circle(89,y,2.8,"#EAD19F","#705134",.8,.86)
    c.polygon([(-111,-10),(96,0),(111,12),(91,23),(-116,8)],"#422B20",INK,2.5,.85)
    c.line([(-111,-8),(95,2)],"#94694D",1.8,.86)
    # Projected hinged leaf.  closed=0 points left; closed=1 covers opening.
    projected=-178*math.cos(closed*math.pi)
    hinge=-91
    outer=hinge+projected
    skew=24*math.sin(math.pi*closed)+16*(1-closed)
    top=-405+skew
    bot=-6+skew*.14
    c.polygon([(hinge,-405),(outer,top),(outer,bot),(hinge,-6)],
              "#63432E",INK,2.6,.9)
    if abs(projected)>18:
        def xp(q): return hinge+projected*q
        c.polygon([(xp(.08),-386),(xp(.91),top+20),(xp(.91),top+158),(xp(.08),-246)],
                  "#654630","#432715",2.3,.92)
        c.polygon([(xp(.08),-222),(xp(.91),top+183),(xp(.91),bot-20),(xp(.08),-25)],
                  "#5D3C29","#412615",2.3,.92)
        c.line([(xp(.96),top+5),(xp(.96),bot-4)],"#A1714D",1.1,.93)
        # Brass lock turns with the leaf; visible on closed-facing side.
        c.ellipse(xp(.83),(-204+top*.03),3.5,4.5,"#AC8A47",INK,.8,.94)

def draw_gamepad(c):
    p=[(-46,-8),(-42,-25),(-31,-33),(-11,-35),(11,-35),(32,-31),
       (42,-22),(46,-5),(43,8),(35,10),(22,-1),(9,-8),(-11,-8),
       (-25,1),(-36,11),(-43,7)]
    c.polygon(p,"#544A65",INK,2,0)
    c.line([(-24,-25),(-24,-11)],"#282231",4,1)
    c.line([(-31,-18),(-17,-18)],"#282231",4,1)
    for x,y,col in [(26,-27,"#72BAC1"),(33,-19,"#CF8B8D"),(26,-12,"#D8BE7A"),(19,-19,"#84B49C")]:
        c.circle(x,y,2.8,col,"#272130",.7,1)
    c.circle(-7,-14,4,"#37303D",layer=1)
    c.circle(10,-14,4,"#37303D",layer=1)
    c.rect(-3,-27,7,2,"#8D829A",layer=1)

def draw_tv_screen(c,broken=False):
    c.polygon([(-132,-360),(132,-354),(140,-185),(-130,-193)],"#16131F",INK,2.5,0)
    c.polygon([(-126,-354),(126,-348),(130,-199),(-124,-205)],"#30234F",layer=.1)
    c.polygon([(-123,-352),(126,-346),(127,-252),(-122,-259)],"#362450",layer=.2)
    c.text(1,-322,"NEXT EPISODE",20,"#FBF6FD",layer=1,stroke="#4C3060",stroke_width=.4)
    c.ellipse(1,-280,20,22,"#45315E","#B486BF",2,.4)
    c.line([(15,-297),(21,-282),(17,-267)],"#DF72A9",2.5,.5)
    c.polygon([(-4,-291),(11,-281),(-4,-271)],"#FAEFFE",layer=.8)
    for i in range(4):
        c.polygon([(-114+i*60,-242),(-65+i*60,-241),(-64+i*60,-217),(-113+i*60,-219)],
                  mix("#60508A","#66558F",i/4),layer=.7)
    c.line([(-129,-357),(130,-351),(136,-200)], "#8A9BAF", 1.8, .85, opacity=.66)
    c.polygon([(-116,-348),(-73,-347),(-112,-257),(-121,-257)],
              "#BBA1EF", layer=.85, opacity=.19)
    c.circle(120,-194,2.4,"#60D6CB",layer=.9)
    c.line([(-121,-206),(130,-199)],"#181522",2,1)
    c.polygon([(-17,-191),(18,-190),(18,-166),(-17,-167)],"#3C3449",INK,1.6,0)
    c.polygon([(-65,-162),(-15,-169),(20,-168),(66,-159),(57,-155),(-65,-157)],
              "#332C40",INK,1.8,0)
    if broken:
        c.line([(-102,-351),(-33,-291),(15,-271),(54,-216)],"#C0A9D4",1.6,2)
        c.line([(-33,-291),(-79,-249),(-124,-238)],"#C0A9D4",1.5,2)
        c.line([(15,-271),(65,-296),(128,-286)],"#C0A9D4",1.2,2)

def draw_tv_cabinet(c):
    c.polygon([(-132,-104),(115,-92),(138,-104),(-110,-120)],"#624547",INK,2,0)
    c.polygon([(115,-92),(138,-104),(139,0),(115,18)],"#2D2026",INK,2,0)
    c.polygon([(-132,-104),(115,-92),(115,18),(-132,2)],"#4A2E31",INK,2.3,0)
    c.polygon([(-124,-96),(-13,-91),(-13,4),(-124,-2)],"#41272D","#281B25",2,.2)
    c.polygon([(-5,-90),(106,-85),(106,10),(-5,4)],"#472C31","#281B25",2,.2)
    c.line([(-120,-92),(-120,-7),(-17,0)],"#6E4548",1.3,.3)
    c.line([(0,-85),(0,-1),(101,5)],"#694145",1.3,.3)
    c.rect(-27,-58,4,12,"#CFAC78",layer=.5)
    c.rect(8,-56,4,12,"#D4B781",layer=.5)
    c.polygon([(-113,-121),(-77,-133),(-25,-130),(-35,-118)],"#DDDBE9",INK,1.3,.5)

def draw_phone(c,broken=False):
    c.polygon([(-77,-280),(70,-288),(90,-7),(-57,3)],"#171A25","#090B13",3,0)
    c.polygon([(-69,-269),(62,-276),(80,-19),(-51,-10)],"#242A3C",layer=.1)
    c.line([(-73,-278),(66,-285),(86,-8)],"#8C9CAF",2.3,.23)
    c.line([(78,-176),(80,-151)],"#B7C9D4",2.7,.24)
    c.polygon([(-63,-262),(-40,-264),(-30,-173),(-46,-172)],
              "#E7F8FF", layer=.36, opacity=.21)
    c.line([(-2,-16),(28,-18)], "#C9DAE6", 2, .42, opacity=.66)
    c.line([(-13,-276),(8,-277)],"#D9E1E5",3,.4)
    c.circle(16,-278,2.1,"#4B5569",layer=.4)
    # Social media cards, profile dots and caption bars.
    cards=[(-64,-262,123,47,"#B745C8","#593DE5"),(-58,-174,126,78,"#408EF1","#42C9E1"),(-50,-49,126,28,"#FAAD4B","#FA7060")]
    for x,y,w,h,col1,col2 in cards:
        gradient_rect(c,x,y,w,h,col1,col2,10,.3)
    for y in [-207,-87]:
        c.circle(-54+(y+207)*.05,y,3.5,"#EA72A8",layer=.4)
        c.line([(-45+(y+207)*.05,y),(-21+(y+207)*.05,y-1)],"#C8CEDB",2.5,.4)
        c.circle(-52+(y+207)*.05,y+18,4,"#36415C",layer=.4)
        c.line([(-42+(y+207)*.05,y+17),(4+(y+207)*.05,y+15)],"#303B52",4,.4)
    if broken:
        c.line([(-31,-280),(-7,-200),(42,-139),(10,-73),(23,-14)],"#E9D8FF",1.4,1)
        c.line([(-7,-200),(-58,-169)],"#B3CBDF",1.3,1)
        c.line([(42,-139),(72,-194)],"#C2B3DC",1.1,1)
        c.line([(10,-73),(-45,-88)],"#DBD8E9",1.2,1)

def draw_notifications(c,frame):
    for i,(x,y,label,r) in enumerate([(-98,-226,"+1",22),(15,-224,"99+",24),(-12,-385,"1K",21)]):
        drift=-((frame-378)*(.65+i*.2))%31
        a=.75 if i<2 else .45
        c.circle(x,y+drift,r,"#CD3B68",layer=1,opacity=a)
        c.text(x,y+drift,label,18,"#FAD7E0",layer=1.2,opacity=a)
    heart(c,-138,-286,25,"#CD477C",2,.9)
    heart(c,0,-120,32,"#599AEE",2,.85)
    heart(c,-126,-91,9,"#EA607D",2,.95)

def burger_bun_top(c):
    pts=[(-99,0)]
    for i in range(25):
        a=math.pi-i*math.pi/24
        pts.append((99*math.cos(a),-61*math.sin(a)))
    pts.append((99,0))
    c.polygon(pts,"#E5AE56",INK,4,0)
    c.polygon([(-91,-16),(-85,-31),(-71,-42),(-50,-51),(-21,-57),(5,-59),(30,-54),(-2,-46),(-43,-38)],
              "#F4C777",layer=.2)
    c.line([(-95,0),(96,0)],"#9E652F",2,.3)
    for i in range(11):
        x=-73+noise(i+1)*146
        yy=-13-noise(i+9)*28
        c.ellipse(x,yy,1.7,3.7,"#FFF3CF",layer=.5,angle=noise(i+21)-.5)

def burger_bottom(c):
    rr(c,-98,0,196,23,11,"#DCA14A",INK,3.6,0)
    c.line([(-86,4),(80,4)],"#F3C778",2.2,.2)

def burger_patty(c):
    pts=[(-100,0),(-91,-6),(-69,-5),(-47,-8),(-23,-5),(0,-9),(24,-6),(43,-8),(67,-6),(88,-8),(102,-1),(95,9),(-90,10)]
    c.polygon(pts,"#4E2C1F",INK,3.2,0)
    c.line([(-87,2),(-54,0),(-22,2),(13,-1),(49,1),(83,-1)],"#70432C",2,.1)

def burger_lettuce(c):
    pts=[(-108,0),(-94,-7),(-79,-5),(-65,-9),(-47,-4),(-29,-11),(-8,-6),(9,-10),
         (28,-5),(48,-9),(68,-4),(85,-9),(107,-4),(110,3),(90,8),(70,4),(51,8),
         (30,3),(11,8),(-8,4),(-28,9),(-50,4),(-72,9),(-94,4)]
    c.polygon(pts,"#81B45B",INK,3,0)
    c.line([(-95,-1),(-74,1),(-53,-2),(-32,1),(-11,-2),(10,0),(31,-1),(52,1),(75,-2),(96,0)],
           "#A4D175",1.5,.2)

def burger_cheese(c):
    c.polygon([(-98,0),(98,-1),(80,10),(68,19),(53,7),(-40,8),(-55,17),(-68,6),(-93,7)],
              "#F4D34B",INK,2.3,0)

def draw_soda(c):
    c.polygon([(-35,-105),(34,-105),(23,0),(-24,0)],"#D63337",INK,3,0)
    c.polygon([(-32,-100),(-21,-99),(-16,-8),(-23,-8)],"#EE4F50",layer=.1)
    c.polygon([(-31,-66),(31,-66),(27,-40),(-28,-40)],"#FFF4E5",layer=.3)
    c.polygon([(-39,-112),(37,-112),(35,-103),(-37,-103)],"#F0E6D8",INK,2.8,.4)
    c.line([(4,-114),(12,-152),(28,-155)],"#FFFFF2",5,.2)
    c.line([(4,-114),(12,-152),(28,-155)],"#D4D7D4",1,.3)

def draw_fries(c):
    for i,(xx,hh) in enumerate([(-20,65),(-11,82),(-1,71),(9,86),(19,67)]):
        c.polygon([(xx,-24),(xx-4,-hh),(xx+2,-hh-1),(xx+6,-24)],
                  "#DDB349",INK,1.3,.1)
        c.line([(xx-1,-hh+3),(xx+2,-30)],"#F6D979",1,.2)
    c.polygon([(-28,-38),(28,-38),(22,15),(-21,15)],"#A82C38",INK,2.4,.3)
    c.polygon([(-21,-35),(-12,-34),(-11,9),(-18,9)],"#DB3C48",layer=.4)

def draw_slot(c,frame):
    # Red cabinet, visible side, brass head and three mechanical reels.
    c.polygon([(82,-339),(111,-352),(113,-2),(87,16)],"#66171D",INK,2.4,0)
    c.polygon([(-90,-340),(82,-339),(87,16),(-88,14)],"#9A242C",INK,2.8,.1)
    c.polygon([(-83,-331),(-68,-331),(-66,4),(-82,3)],"#B7373C",layer=.2)
    c.polygon([(-99,-367),(86,-371),(112,-359),(112,-339),(87,-327),(-99,-337)],
              "#A7822F",INK,2.4,.3)
    c.polygon([(-94,-362),(85,-366),(87,-338),(-94,-341)],"#D3AD47","#6C531E",1.8,.4)
    c.line([(-89,-359),(82,-363)],"#F0D66C",2,.5)
    c.polygon([(-74,-325),(73,-324),(75,-255),(-73,-256)],"#3D1720",INK,2,.5)
    for rowy in [-319,-262]:
        for i in range(16):
            col="#E3C668" if (i+frame//5)%3 else "#AF8B40"
            c.circle(-66+i*8.7,rowy,2.3,col,"#594323",.6,.7)
    c.text(0,-290,"777",42,"#E7BF50",layer=.9,stroke="#71541D",stroke_width=1.3)
    c.polygon([(-75,-244),(77,-244),(80,-164),(-74,-162)],"#F4EEE0",INK,2.4,.6)
    for i in range(3):
        xx=-70+i*49
        c.rect(xx,-238,44,69,"#F6EFE7","#E2C4C1",1,.7)
        c.text(xx+22,-201,"7",42,"#D46262",layer=.9,stroke="#EA8D82",stroke_width=.5)
        c.line([(xx+3,-231),(xx+40,-231)],"#E6B7AE",1.2,.85)
        c.line([(xx+3,-173),(xx+40,-173)],"#DD918A",1.3,.85)
    for row_y in (-246, -161, -73):
        c.line([(-82,row_y),(79,row_y-1)],"#E9BE6B",2.1,.95,opacity=.75)
    c.polygon([(-74,-240),(-51,-240),(-60,-165),(-72,-165)],
              "#FFF7D2", layer=.86, opacity=.38)
    c.polygon([(-66,-140),(68,-141),(68,-114),(-64,-111)],"#441D22",INK,2,.8)
    c.line([(-58,-132),(59,-134)],"#1A151A",7,.9)
    c.rect(-71,-28,151,4,"#DAB344",layer=.9)
    c.circle(80,-186,6,"#E5C258",INK,1.4,1)
    outlined_line(c,[(82,-187),(103,-249)],"#B4B8C3",5,.8,1.5)
    c.circle(105,-259,14,"#D94750",INK,2.4,1)
    c.ellipse(101,-264,6,7,"#F06A6B",layer=1.1,opacity=.7)

def coin(c,x,y,r,phase,layer=1,opacity=1):
    rx=max(1.1,r*abs(math.cos(phase)))
    c.ellipse(x+1.4,y+1,rx,r,"#9B702C",INK,.7,layer,opacity)
    c.ellipse(x,y,rx,r,"#E3C258","#8A682B",.7,layer+.1,opacity)
    if rx>3:
        c.ellipse(x-1,y-1,rx*.66,r*.73,"#EBD16E","#F5DF8A",.8,layer+.2,opacity)

def draw_bottle(c,fill="#AA732C"):
    p=[(-6,-83),(6,-83),(6,-62),(11,-54),(13,-39),(13,0),(-13,0),(-13,-39),(-11,-54),(-6,-62)]
    c.polygon(p,fill,INK,2.8,0)
    c.rect(-7,-88,14,6,"#E4C66B",INK,1.3,.2)
    c.rect(-11,-37,22,21,"#EEE5CA",INK,1,.4)
    c.line([(-7,-73),(-7,-59),(-9,-49),(-9,-5)],"#D4B967",1.3,.3,opacity=.7)

def draw_mug(c):
    c.ellipse(24,-23,16,17,"#B58D35",INK,3,0)
    c.ellipse(24,-23,9,10,"#0A0D15",INK,2,.1)
    rr(c,-19,-44,42,47,4,"#E1B03B",INK,3,.2)
    c.rect(-12,-37,7,34,"#F2CB54",layer=.4)
    c.ellipse(1,-42,22,7,"#1F1918",INK,2,.5)
    for x,y,r in [(-12,-44,9),(-2,-46,10),(9,-46,9),(17,-43,7)]:
        c.circle(x,y,r,"#FFFBEB",INK,2,.6)
    c.line([(-13,-42),(-7,-38)],"#EEE1C7",1,.7)

def draw_table(c):
    c.ellipse(0,0,67,12,"#3F332F",INK,3,0)
    c.rect(-9,-185,18,183,"#444349",INK,3,.1)
    c.rect(-6,-182,4,174,"#76717A",layer=.2)
    c.ellipse(0,-190,114,17,"#39261E",INK,3,.3)
    c.ellipse(0,-196,112,16,"#8D6445",INK,3,.4)
    c.ellipse(-5,-199,101,11,"#9B7051",layer=.5)
    c.line([(-91,-192),(-59,-187),(0,-183),(65,-188),(97,-196)],"#B58460",1,.6)

def draw_bed(c):
    # Flat illustration uses genuine back/side panels rather than a bed pictogram.
    c.polygon([(101,-158),(221,-170),(220,-14),(103,6)],"#5B4844",INK,2.5,0)
    c.polygon([(110,-157),(212,-164),(211,-17),(111,-3)],"#6A5650",layer=.1)
    c.polygon([(-123,-123),(104,-91),(209,-106),(-20,-136)],"#8E92B4",INK,2,.2)
    c.polygon([(-123,-116),(104,-86),(104,-29),(-123,-55)],"#BAC2E3",INK,2.2,.3)
    c.polygon([(104,-86),(209,-103),(208,-45),(104,-29)],"#A5B1D6",INK,2,.3)
    c.polygon([(-120,-54),(104,-29),(208,-45),(207,3),(104,20),(-120,-8)],
              "#6C5149",INK,2.3,.4)
    c.line([(-115,-49),(100,-25),(100,14)],"#98726A",1.5,.5)
    c.line([(107,-26),(203,-41)],"#8F7168",1.3,.5)
    # Blue folded duvet and pillow, with seam/side thickness.
    c.polygon([(-120,-135),(25,-146),(172,-126),(27,-108)],"#556DA5",INK,2,.6)
    c.polygon([(-120,-135),(27,-108),(27,-91),(-120,-116)],"#455C8C",INK,1.8,.7)
    c.polygon([(27,-108),(172,-126),(172,-110),(27,-91)],"#6B80B6",INK,1.8,.7)
    c.polygon([(-18,-123),(91,-134),(131,-129),(20,-115)],"#849ACE",INK,1.7,.8)
    c.polygon([(-18,-123),(20,-115),(20,-99),(-18,-106)],"#91A7DB",INK,1.7,.8)
    c.polygon([(20,-115),(131,-129),(129,-112),(20,-99)],"#A3B5E0",INK,1.7,.8)
    for u in (.2,.43,.66,.86):
        x = -116 + u*274
        y = -132 + u*8
        c.line([(x,y),(x+17,y+14)],"#A6BCE1",1.4,.85,opacity=.62)
    c.line([(-113,-116),(25,-91),(162,-108)],"#C2D1EC",1.65,.86,opacity=.65)
    # Low foot board behind near bed edge.
    c.polygon([(-131,-139),(-119,-136),(-119,-8),(-131,-7)],"#69462D",INK,2.2,.9)

def draw_bedside(c):
    c.polygon([(-49,-127),(33,-121),(50,-137),(-32,-144)],"#735335",INK,2.3,0)
    c.polygon([(33,-121),(50,-137),(50,-11),(33,3)],"#453020",INK,2.4,.1)
    c.polygon([(-49,-127),(33,-121),(33,3),(-49,-4)],"#5A3A24",INK,2.5,.2)
    for y in [-119,-60]:
        c.polygon([(-41,y),(25,y+5),(25,y+53),(-41,y+48)],
                  "#654326","#402915",2,.3)
        c.line([(-37,y+5),(21,y+9),(21,y+46)],"#8C623A",1.7,.4)
        c.polygon([(-13,y+24),(-1,y+25),(-1,y+30),(-13,y+29)],
                  "#CCA563","#AC884A",.8,.5)

def draw_clock(c,ring=False,frame=0):
    # Source alarm clock is a red rim and pale circular face with two bells.
    c.line([(-12,20),(-18,28)],"#55505D",4,0)
    c.line([(13,20),(18,28)],"#55505D",4,0)
    c.ellipse(0,0,24,25,"#A12635",INK,2.4,.1)
    c.ellipse(0,0,23,24,"#BC7844",layer=.2)
    c.ellipse(1,-1,20,21,"#FFFCEB","#E2C9BA",1.4,.3)
    c.polygon([(-13,-15),(5,-21),(11,-19),(-13,7)],
              "#FFFFFF",layer=.46,opacity=.59)
    for i in range(12):
        a=i*math.pi/6
        c.line([(1+15*math.sin(a),-1-16*math.cos(a)),(1+18*math.sin(a),-1-19*math.cos(a))],
               "#605766",1,.5)
    c.line([(1,-16),(1,-1),(11,5)],"#35323E",2,.6)
    c.circle(1,-1,2.2,"#4C3B43",layer=.7)
    c.ellipse(-16,-23,9,5,"#AEB2B8","#43424D",1.5,.1,angle=-.3)
    c.ellipse(16,-23,9,5,"#AEB2B8","#43424D",1.5,.1,angle=.3)
    c.line([(0,-28),(0,-34)],"#A3A6AC",2,.1)
    c.line([(-17,-17),(-20,-20)],"#5E616A",2,.2)
    c.line([(16,-17),(20,-20)],"#5E616A",2,.2)
    if ring:
        for side in [-1,1]:
            for j in range(3):
                pts=[]
                for i in range(9):
                    a=(-.9+i*.13) if side>0 else (math.pi+.9-i*.13)
                    r=31+j*4+1.5*math.sin(frame*.6)
                    pts.append((math.cos(a)*r,-17+math.sin(a)*r))
                c.line(pts,"#B8BBC6",.8,.8,opacity=.65)

def debris(c,frame,impact,origin,colors,count=13,speed=1):
    dt=frame-impact
    if dt<1 or dt>40:return
    for i in range(count):
        vx=(noise(i+73)*18-5)*speed
        vy=(-8-noise(i+79)*12)*speed
        x=origin[0]+vx*dt
        y=origin[1]+vy*dt+.45*dt*dt
        sz=3+noise(i+85)*8
        t=TransformCanvas(c,x,y,angle=(noise(i+13)-.5)*dt*.19,
                          opacity=clamp((43-dt)/12),layer=2+i*.001)
        t.polygon([(-sz,-sz*.5),(sz*.8,-sz),(sz,sz*.6),(-sz*.5,sz)],
                  colors[i%len(colors)],INK,.8)

def _root_progress(frame):
    # Import late to avoid a cycle if motion imports props event metadata.
    from motion import root_progress
    return root_progress(frame)

def prop_origin(stage,name):
    from motion import prop_world_step,prop_art_offset
    x,y=stage.foot(prop_world_step(name))
    dx,dy=prop_art_offset(name,stage.frame)
    return x+dx,y+dy

def draw_props(canvas,frame,stage,anchors):
    """Draw every active prop, including overlaps, and the one persistent clock."""
    from motion import PROP_EVENTS
    for name,ev in EVENTS.items():
        if not ev["appear"]<=frame<=ev["end"]:continue
        x,y=prop_origin(stage,name)
        age=frame-ev["appear"]
        opacity=ease(age/5)
        dt=frame-ev["hit"]
        fitted=TransformCanvas(canvas,x,y,opacity=opacity,layer=PROP_LAYER)
        base=PropFitCanvas(fitted,*PROP_EVENTS[name].get('art_scale',(1,1)))
        if age<11:
            canvas.glow(x,y-160,180,"#9D48C1",.18*math.sin(math.pi*clamp(age/11)),PROP_LAYER-2)
        # The source's lit screens and blue bedding tint the nearby dark
        # set throughout their hold, not only during the summon flash.
        if name in {'door','tv','phone','bed'}:
            last={'door':85,'tv':149,'phone':420,'bed':888}[name]
            strength=opacity*(1-ease((frame-last)/7))
            tint={'door':'#A84ECD','tv':'#8068BA','phone':'#658EE2','bed':'#7198D8'}[name]
            cy=y-180 if name!='bed' else y-65
            canvas.glow(x+16,cy,215,tint,.10*strength,PROP_LAYER-3)
            canvas.glow(x+8,y-5,145,tint,.12*strength,PROP_LAYER-2.5)

        if name=="door":
            close=ease((frame-83)/4)
            fade=1-ease((frame-87)/5)
            if frame>87:
                fall=frame-87
                c=TransformCanvas(base,fall*1.7,fall*fall*.34,angle=fall*.011,
                                  opacity=fade)
            else:c=base
            draw_door(c,frame,close)

        elif name=="tv":
            if dt<=0:
                draw_tv_screen(PropFitCanvas(base,.94,1))
                draw_tv_cabinet(base)
                draw_gamepad(TransformCanvas(base,64,-104,layer=2))
            else:
                # Television, cupboard and controller are independent named pieces.
                t=clamp(dt/35)
                monitor=TransformCanvas(base,dt*5,-dt*9+.38*dt*dt,
                                         angle=-dt*.031,opacity=1-ease((dt-28)/8))
                draw_tv_screen(PropFitCanvas(monitor,.94,1),True)
                cdt=max(0,dt-4)
                cupboard=TransformCanvas(base,cdt*7,cdt*cdt*.58-cdt*2,
                                          angle=cdt*.041,opacity=1-ease((dt-31)/6))
                draw_tv_cabinet(cupboard)
                controller=TransformCanvas(base,64+dt*8,-104-dt*11+.42*dt*dt,
                                            angle=dt*.13,opacity=1-ease((dt-29)/7),layer=4)
                draw_gamepad(controller)
                debris(base,frame,ev["hit"],(0,-270),["#605180","#242231","#CFBADB"],12)

        elif name=="phone":
            if frame<=420:
                recoil=(.035*math.sin((frame-396)*1.1)*math.exp(-max(0,frame-396)/5)
                        if frame>=396 else 0)
                if frame>=408:recoil+=.045*math.sin((frame-408)*1.15)*math.exp(-(frame-408)/5)
                c=TransformCanvas(base,angle=-.03+recoil)
                draw_phone(c,dt>0)
                if dt<1:draw_notifications(c,frame)
            else:
                t=frame-420
                c=TransformCanvas(base,t*13,-t*13+t*t*.8,angle=t*.11,
                                  opacity=1-ease((t-9)/6))
                draw_phone(c,True)
                debris(base,frame,420,(0,-156),["#2A92E0","#8845CE","#252B42","#E580A1"],17)
            if 0<dt<12:
                for i in range(3):
                    t=TransformCanvas(base,-70+dt*(-3+i*4),-228-dt*(8+i*2),
                                      angle=dt*.07,opacity=1-dt/12,layer=4)
                    heart(t,0,0,18+i*4,["#E95185","#4C9AE9","#B24DCD"][i],0)

        elif name=="burger":
            # Main sandwich floats above the drink/fries as in the source.
            parts=[("bottom",burger_bottom,12,-105),
                   ("cheese",burger_cheese,12,-114),
                   ("patty",burger_patty,12,-128),
                   ("lettuce",burger_lettuce,12,-118),
                   ("top",burger_bun_top,12,-139)]
            for i,(part,fn,px,py) in enumerate(parts):
                if dt>0:
                    vx=[6,9,7,10,8][i];vy=[-1,-6,-4,-8,-12][i]
                    c=TransformCanvas(base,px+vx*dt,py+vy*dt+.38*dt*dt,
                                      angle=(i-2)*.017*dt,opacity=1-ease((dt-32)/14),
                                      layer=i*.05)
                else:c=TransformCanvas(base,px,py,layer=i*.05)
                fn(c)
            cupdt=max(0,frame-492)
            drink=TransformCanvas(base,-84+cupdt*8,60-cupdt*7+cupdt**2*.5,
                                  angle=cupdt*.09,opacity=1-ease((cupdt-27)/9),layer=2)
            draw_soda(PropFitCanvas(drink,1,.94))
            fries=TransformCanvas(base,-129+max(0,dt)*4,14-max(0,dt)*5+max(0,dt)**2*.4,
                                  angle=-max(0,dt)*.07,opacity=1-ease((dt-30)/14),layer=1)
            draw_fries(PropFitCanvas(fries,.55,.82))
            if dt>0:
                debris(base,frame,ev["hit"],(50,-170),["#E5B95D","#67A84B","#D9BF55"],8,.7)

        elif name=="slot":
            # The punch releases coins; the later kick topples the whole cabinet.
            launch=max(0,frame-762)
            recoil=_key_value(frame,((734,0),(736,.17),(742,.035),
                                     (748,.06),(750,-.08),(756,0),(762,.12)))
            c=TransformCanvas(base,launch*6,-launch*2+launch*launch*.55,
                              angle=launch*.04+recoil,
                              opacity=1-ease((launch-31)/13))
            draw_slot(c,frame)
            if 0<=dt<=58:
                for i in range(36):
                    delay=int(noise(i+98)*8)
                    t=dt-delay
                    if t<0:continue
                    theta=-math.pi*.93+noise(i+65)*math.pi*.96
                    velocity=8+noise(i+51)*15
                    xx=math.cos(theta)*velocity*t
                    yy=-132+math.sin(theta)*velocity*t+.34*t*t
                    coin(base,xx,yy,4+noise(i+3)*5,t*.23+i,layer=3,
                         opacity=1-ease((t-40)/17))

        elif name=="drinks":
            elapsed=max(0,dt)
            tabledt=max(0,frame-834)
            table=TransformCanvas(base,tabledt*8,tabledt*tabledt*.7-tabledt*4,
                                  angle=tabledt*.08,opacity=1-ease((tabledt-22)/9))
            draw_table(table)
            objects=[("bottle",-85,"#AE772D"),("bottle",-57,"#1E6039"),("bottle",-5,"#AF752C"),
                     ("mug",24,None),("mug",54,None)]
            for i,(kind,px,col) in enumerate(objects):
                objdt=max(0,frame-834) if i==0 else elapsed
                vy=-10-i*1.9
                obj=TransformCanvas(base,px+objdt*(4+i*2.7),-188+objdt*vy+objdt*objdt*.5,
                                    angle=objdt*(.08+.025*i)*(-1 if i%2 else 1),
                                    opacity=1-ease((objdt-22)/10),layer=.6+i*.02)
                if kind=="bottle":draw_bottle(obj,col)
                else:draw_mug(PropFitCanvas(obj,.96,.84))
            if dt>3:debris(base,frame,ev["hit"]+3,(0,-214),["#BE963B","#4B8A58","#D8DCD0"],15)

        elif name=="bed":
            bdt=max(0,dt)
            # Stable base pose until impact; bed and cabinet take different paths.
            bed=TransformCanvas(base,bdt*6,-bdt*19+bdt*bdt*.42,
                                angle=-bdt*.043,opacity=1-ease((bdt-38)/14))
            draw_bed(bed)
            cabinet_dt=max(0,frame-906)
            bedside=TransformCanvas(base,-68+cabinet_dt*11,67-cabinet_dt*2+cabinet_dt*cabinet_dt*.7,
                                    angle=cabinet_dt*.08,opacity=1-ease((cabinet_dt-26)/12),layer=2)
            draw_bedside(bedside)
            if frame<889:
                for i in range(3):
                    q=((frame-858)*.7+i*38)%115
                    base.text(56+math.sin(i+frame*.025)*10,-207-q,"Z",27-i*3,
                              "#9A9CB7",layer=3,opacity=.5*(1-q/130))

    # Clock is one continuing object through mount, airborne, held, thrown, hit, fall.
    if 858<=frame<=975:
        anchor=anchors.get("clock")
        if anchor is not None:
            x,y=anchor
            angle=anchors.get("clock_angle",0)
            alpha=anchors.get("clock_opacity",1-ease((frame-963)/12))
        else:
            bx,by=prop_origin(stage,"bed")
            sx,sy=PROP_EVENTS['bed'].get('art_scale',(1,1))
            mount=(bx-64.5*sx,by-122*sy)
            if frame<888:
                x,y=mount;angle=math.sin(frame*.5)*.018;alpha=ease((frame-858)/5)
            elif frame<918:
                p=ease((frame-888)/30)
                hand=anchors.get("hero_hands",{}).get("near",(390,980))
                x=mount[0]*(1-p)+hand[0]*p
                y=mount[1]*(1-p)+hand[1]*p-95*math.sin(math.pi*p)
                angle=-(frame-888)*.065;alpha=1
            else:
                # Motion owns this range. Missing anchors is an integration error,
                # not a reason to respawn another clock at the old bed location.
                return
        clock=TransformCanvas(canvas,x,y,angle=angle,opacity=alpha,layer=82)
        draw_clock(clock,frame<924,frame)


def _ring(c,x,y,r,color,width,layer,opacity,flatten=1):
    points=[(x+r*math.cos(i*2*math.pi/64),y+r*math.sin(i*2*math.pi/64)*flatten)
            for i in range(65)]
    c.line(points,color,width,layer,opacity)

def _impact_burst(canvas,x,y,age,event_frame,kind):
    """Source-shaped rounded rays: three bright frames, three faint tail frames."""
    if age<0 or age>=6:return
    if event_frame==600:
        # This source cue is the long lavender radial flash behind Doubt's
        # grabbed head, distinct from the compact white uppercut at F576.
        strength=[1.0,.70,.35,.12,.06,.02][int(age)]
        canvas.glow(x,y,82+age*6,"#B2A0F1",.32*strength,55)
        for i,theta in enumerate((-3.02,-2.55,-1.87,-1.29,-.68,-.05,.54,1.08,1.79,2.42)):
            start=48+age*4;reach=(174+59*noise(i+600))*(1+.03*age)
            a=(x+start*math.cos(theta),y+start*math.sin(theta))
            b=(x+reach*math.cos(theta),y+reach*math.sin(theta))
            canvas.line([a,b],"#B6ADEE",1.7,55.1+i*.001,strength*.86)
        return
    spirit=(kind in {"breakout","grapple"} or 530<=event_frame<=672)
    halo="#DCC9EA" if spirit else "#FFF0B7"
    power={"clock":1.60,"throw":1.22,"breakout":1.17,"grapple":.72}.get(kind,1.0)
    # At the F576 camera scale, these local 8-10px bars become the source's
    # roughly 10-13px screen strokes.  Detached long bars are the actual motif;
    # thin triangles meeting at the center produced the wrong wire-star look.
    if age<3:
        alpha=[1.0,.87,.34][int(age)]
        expansion=[1.0,1.08,1.15][int(age)]
        radius=71*power*expansion
        canvas.glow(x,y,54*power+age*8,halo,.52*alpha,119)
        angles=(-2.99,-2.60,-1.79,-1.09,-.53,.34,.86,1.47,2.28)
        lengths=(.76,1.00,.94,.97,1.12,1.25,1.22,1.22,.86)
        for i,(theta,mult) in enumerate(zip(angles,lengths)):
            theta+=.035*math.sin(event_frame*.19+i*1.7)
            reach=radius*mult
            start=reach*(.37+.055*noise(i+event_frame))
            width=(4.4+1.2*noise(i+event_frame+3))*power
            a=(x+start*math.cos(theta),y+start*math.sin(theta))
            b=(x+reach*math.cos(theta),y+reach*math.sin(theta))
            # Soft cream fringe plus one displaced translucent prior ray give
            # the source's glow/afterimage while preserving solid rounded cores.
            canvas.line([a,b],halo,width+6.5*power,120+i*.001,alpha*.20)
            lag=6.5*power
            lag_a=(a[0]-math.cos(theta)*lag,a[1]-math.sin(theta)*lag)
            lag_b=(b[0]+math.cos(theta)*lag,b[1]+math.sin(theta)*lag)
            canvas.line([lag_a,lag_b],"#C8CAC2",width+1.5,120.1+i*.001,alpha*.28)
            canvas.line([a,b],"#FFFEF2",width,121+i*.001,alpha)
        star(canvas,x,y,13*power,"#FFFDF0",122,alpha)
        canvas.circle(x,y,4*power,"#FFFFFF",layer=123,opacity=alpha)
        _ring(canvas,x,y,(23+age*7)*power,halo,1.2,122,alpha*.18)
    else:
        # The reference does not hold a large bright wheel on screen.
        tail=(6-age)/3
        canvas.glow(x,y,65*power+age*5,halo,.13*tail,119)
        _ring(canvas,x,y,(49+age*13)*power,halo,1.1,120,tail*.075)
    if 0<age<5:
        for i in range(5):
            theta=i*math.pi*.41+.3+noise(i+event_frame)*.25
            radius=(13+age*(10+noise(i+70)*9))*power
            px=x+radius*math.cos(theta)
            py=y+radius*math.sin(theta)+.5*age*age
            star(canvas,px,py,(1.8+noise(i+31))*power,halo,124,
                 clamp((5-age)/4)*.28)

def draw_effects(canvas,frame,stage,anchors):
    """FX pass placed after actors, using motion-owned immutable contact anchors."""
    for event in anchors.get("impacts",[]):
        age=event.get("age",frame-event["frame"])
        if 0<=age<=7:
            point=event.get("point",event.get("position"))
            if point is not None:
                if event['frame']==600 and anchors.get('enemy_poses',{}).get('DOUBT'):
                    point=anchors['enemy_poses']['DOUBT']['head']
                _impact_burst(canvas,point[0],point[1],age,
                              event["frame"],event.get("kind","punch"))
    # Summoning power lives on the antagonist's hands, not the prop bounding box.
    strength=float(anchors.get("distraction_glow",0))*float(anchors.get("distraction_opacity",1))
    if strength>.002:
        for index,point in enumerate(anchors.get("distraction_hands",{}).values()):
            x,y=point
            canvas.glow(x,y,43,"#A34CD2",.62*strength,114)
            canvas.circle(x,y,7,"#D18AF2",layer=115,opacity=.5*strength)
            canvas.circle(x,y,3,"#F0C8FF",layer=115.1,opacity=.8*strength)
            for i in range(5):
                a=(frame*.11+i*1.256+index*.4)
                r=17+noise(i+17)*13
                star(canvas,x+math.cos(a)*r,y+math.sin(a)*r,
                     1.6+noise(i+10),"#C58BE4",116,strength*.5)


