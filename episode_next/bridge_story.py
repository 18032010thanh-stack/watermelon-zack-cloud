"""THE BRIDGE integrated native-planar story.
Consumes authored state; all characters and artwork are editable semantic
Blender geometry. No reference textures, 3D people or AI imagery.
"""
from planar import *
from bridge_state import layout,audit,support_ok,G,S,D,phase
from bridge_art import art
TIMELINE=[(s["id"],*s["range"]) for s in D["shots"]]
def performer(pic,f,p,name,face,companion=False):
    b=pic.batch(name,70.2 if not companion else 70.)
    hip,sh,head=p["hip"],p["shoulder"],p["head"]
    near=(223,234,239) if companion else (239,237,231)
    far=(151,171,188) if companion else (171,177,188)
    def ink(pts,w,col):
        b.stroke(pts,(w+2.2)*S,(8,13,23))
        b.stroke(pts,w*S,col)
    shadow=pic.batch(name+" / foot contact shadow",47)
    for foot in p["feet"]:
        lift=max(0,G-4.65*S-foot[1])
        if support_ok(f,foot[0]):
            shadow.radial(foot[0]+face*3,G-1.1,13+lift*.26,2.9,(6,12,23),.42*(1-clamp(lift/14)),3,20)
    for i,(knee,ankle,err) in enumerate(p["legs"]):
        ink([hip,knee,ankle,(ankle[0]+face*9*S,ankle[1]+S)],5.2,far if i==0 else near)
        pic.audit["limbs"].append({"actor":name,"leg":i,"lengths":[dist(hip,knee),dist(knee,ankle)],"target_error":err})
    for i,(elbow,palm,err) in enumerate(p["arms"]):
        ink([sh,elbow,palm],5.1,far if i==0 else near)
        pic.audit["contacts"].append({"actor":name,"hand":i,"target":p["hands"][i],"actual":palm,"error":err,"hard_prop_contact":i in p["hard_contacts"]})
        pic.audit["limbs"].append({"actor":name,"arm":i,"lengths":[dist(sh,elbow),dist(elbow,palm)]})
    ink([hip,sh,(head[0],head[1]+8*S)],5.9,near)
    b.circle(head[0]-face*.7*S,head[1]-.3*S,12.5*S,12.5*S,(174,170,153),.5,40)
    b.circle(*head,11.8*S,12*S,(8,13,23),n=40)
    b.circle(*head,10.6*S,10.8*S,near,n=40)
    # No body mirror: the platform has a dry matte face over an open gorge.
    # Shadows belong to the actual visible contact surfaces only.
def accent(pic,f,s):
    if 155<=f<169:
        b=pic.batch("Action / short loose-board motion accent",56)
        a=(1-phase(f,155,169))
        for i in range(3):
            x=330+i*10;y=G+19+i*9+34*phase(f,155,169)
            b.line((x-3,y-9),(x+5,y+4),1.2,(195,173,138),a*.36,False)
    if 404<=f<418 or 610<=f<625:
        n=404 if f<418 else 610
        x=314 if n==404 else 479;y=767 if n==404 else G-95
        b=pic.batch("Action / visible control confirmation",67)
        b.radial(x,y,16,16,(109,218,166),.37*(1-phase(f,n,n+14)),4,24)
    if 905<=f<911:
        x,y=xy(s["hero"]["arms"][1][1],s["companion"]["arms"][1][1],.5)
        q=phase(f,905,911);b=pic.batch("Action / brief high-five contact",73)
        for i in range(6):
            a=i*pi/3+.2
            r=5+q*10;z=r+6*(1-q)
            b.line((x+r*cos(a),y+r*sin(a)),(x+z*cos(a),y+z*sin(a)),1.4,(255,234,191),.85*(1-q),False)
def editorial(pic,glyph,f):
    if glyph is None:return
    if f<48:
        a=phase(f,0,9)*(1-phase(f,32,48))
        if a>.001:
            b=pic.batch("Editorial / opening title",110)
            pic.text(b,glyph,"THE BRIDGE",(360,154),32,(229,232,232),track=2.1,maxwidth=460,alpha=a)
    if 1000<=f<1080:
        a=phase(f,1000,1013)*(1-phase(f,1050,1079))
        if a>.001:
            b=pic.batch("Editorial / closing thought",110)
            pic.text(b,glyph,"KEEP MOVING.",(360,180),31,(232,235,234),track=1.8,maxwidth=530,alpha=a)
def picture(f,glyph=None,draw=True):
    s=layout(f);pic=Picture(s["view"])
    if draw:art(pic,f,s)
    for k,name,args,crew in (("hero","Hero / warm white",s["hero_args"],False),("companion","Companion / cool white",s["companion_args"],True)):
        p=s[k]
        if draw:performer(pic,f,p,name,args["face"],crew)
        else:
            for i,(_,palm,e) in enumerate(p["arms"]):
                pic.audit["contacts"].append({"actor":name,"hand":i,"actual":palm,"target":p["hands"][i],"error":e,"hard_prop_contact":i in p["hard_contacts"]})
    if draw:
        accent(pic,f,s);editorial(pic,glyph,f)
        if s["fade"]>0:
            l,t,r,b=pic.view.bounds
            pic.batch("Editorial / end fade",120).quad(l-2,t-2,r-l+4,b-t+4,(4,8,17),alpha=s["fade"])
    pic.audit["event"]={"scene":s["shot"],"board_attached":s["props"]["test_board_attached"],"board_visible":s["props"]["test_board_visible"],"first_span_open":s["props"]["first_span_open"],"second_span_open":s["props"]["second_span_open"],"first_span_deploy":s["props"]["first_span_deploy"],"second_span_deploy":s["props"]["second_span_deploy"],"hero_feet":s["hero"]["feet"],"companion_feet":s["companion"]["feet"],"hard_contacts":sum(len(s[k]["hard_contacts"]) for k in ("hero","companion")),"palm_gap":dist(s["hero"]["arms"][1][1],s["companion"]["arms"][1][1]),"fade":s["fade"]}
    return pic
def cull(pic):
    l,t,r,b=pic.view.bounds;pad=5/pic.view.zoom
    keep=[]
    for g in pic.groups:
        if not g.v:continue
        xx=[v[0] for v in g.v];yy=[-v[1] for v in g.v]
        if max(xx)>=l-pad and min(xx)<=r+pad and max(yy)>=t-pad and min(yy)<=b+pad:keep.append(g)
    pic.groups=keep
    return pic
