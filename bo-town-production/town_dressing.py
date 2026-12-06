"""Native batched town dressing, exterior V2 candidate. No external assets."""
import math
import bpy
from sets import mat
from sets_school import _round_tree,text
import proplib
def dress(B,W,rng,rects):
    colors={"trim":"#e7dfc9","frame":"#354453","glass":"#6f91ac","curtain":"#b9a68f","roof":"#465364","brick":"#8e5446","concrete":"#a9adb1","curb":"#d6d3c9","white":"#f3e8c7","yellow":"#e9b647","metal":"#414b56","wood":"#89613e","leaf":"#518746","soil":"#695345","red":"#ad433b","blue":"#386f94","bin":"#367262","black":"#29303a","rubber":"#222831","pink":"#d77285","court":"#658f91"}
    M={k:mat("bo2_"+k,c,.55 if k in ("glass","metal") else .8) for k,c in colors.items()}
    def box(x,y,z,w,d,h,m,yaw=0): B.box((x,y,z),(w,d,h),M[m],yaw)
    def cone(x,y,z,r0,r1,h,m,n=12): B.cone((x,y,z),r0,r1,h,M[m],n)
    def asset(name,x,y,z=0,scale=1,yaw=0):
        o=proplib.build(name);o.location=(x,y,z);o.scale=(scale,)*3;o.rotation_euler.z=math.radians(yaw)
    def cable(name,points,r=.055):
        c=bpy.data.curves.new(name,"CURVE");c.dimensions="3D";c.bevel_depth=r;c.bevel_resolution=0
        sp=c.splines.new("POLY");sp.points.add(len(points)-1)
        for p,xyz in zip(sp.points,points): p.co=(*xyz,1)
        o=bpy.data.objects.new(name,c);bpy.context.scene.collection.objects.link(o);c.materials.append(M["black"])
    def inside(x,y): return any(a<x<c and b<y<d for a,b,c,d in rects)
    xs=sorted({r[i] for r in rects for i in (0,2)});ys=sorted({r[i] for r in rects for i in (1,3)})
    # Road union boundaries: no curb crosses junctions.
    for x in xs:
        for a,b in zip(ys,ys[1:]):
            y=(a+b)/2;l,r=inside(x-.01,y),inside(x+.01,y)
            if l==r: continue
            sign=1 if l else -1
            box(x+sign*1.35,y,.12,2.5,b-a,.24,"concrete")
            box(x+sign*.18,y,.21,.36,b-a,.42,"curb")
    for y in ys:
        for a,b in zip(xs,xs[1:]):
            x=(a+b)/2;l,r=inside(x,y-.01),inside(x,y+.01)
            if l==r: continue
            sign=1 if l else -1
            box(x,y+sign*1.35,.12,b-a,2.5,.24,"concrete")
            box(x,y+sign*.18,.21,b-a,.36,.42,"curb")
    for a,b in W["edges"]:
        x,y=W["nodes"][a];u,v=W["nodes"][b];dx,dy=u-x,v-y;L=math.hypot(dx,dy);ax,ay=dx/L,dy/L
        for q in range(13,int(L)-10,6):
            box(x+ax*q,y+ay*q,.025,3 if dx else .22,.22 if dx else 3,.035,"yellow")
        for q,node in ((10.7,a),(L-10.7,b)):
            if node not in ("square","intersection","school","market","park"): continue
            for v in (-6,-4,-2,0,2,4,6):
                box(x+ax*q-ay*v,y+ay*q+ax*v,.028,2.2 if dx else .85,.85 if dx else 2.2,.036,"white")
        xx,yy=x+ax*L/2-ay*7.8,y+ay*L/2+ax*7.8
        box(xx,yy,.035,1.25,1.25,.06,"metal")
        for v in (-.4,-.2,0,.2,.4): box(xx+v,yy,.071,.08,1.05,.02,"black")
    # Shells with actual openings, not a solid box and painted-on windows.
    buildings=list(W["buildings"])+[[-54,18,13,12,10,2],[-18,18,13,12,12,2],[54,18,13,12,12,2],[90,18,13,12,10,2],[126,18,13,12,12,2]]
    walls=["#d5a584","#b9a491","#c2b98e","#a7b5c7","#8ca1b7","#aab7a7","#78909c"]
    for i,(x,y,w,d,h,floors) in enumerate(buildings):
        k="wall"+str(i);M[k]=mat("bo2_"+k,walls[i%len(walls)],.82)
        for side in (-1,1):
            front=x+side*w/2;xx=front-side*.26
            bays=max(2,int(d/4.5));bw=d/bays
            for f in range(floors):
                z0=f*h/floors;fh=h/floors
                for n in range(bays):
                    yy=y-d/2+(n+.5)*bw;ww=min(2.5,bw-.9)
                    lo=z0+1.55;hi=min(z0+fh-.4,lo+3);mid=(lo+hi)/2
                    for sign in (-1,1): box(xx,yy+sign*(bw+ww)/4,z0+fh/2,.52,(bw-ww)/2,fh,k)
                    box(xx,yy,(z0+lo)/2,.52,ww,lo-z0,k)
                    box(xx,yy,(hi+z0+fh)/2,.52,ww,z0+fh-hi,k)
                    box(front-side*.22,yy,mid,.12,ww-.14,hi-lo-.12,"curtain")
                    box(front-side*.10,yy,mid,.08,ww-.24,hi-lo-.22,"glass")
                    for sign in (-1,1):
                        box(front+side*.09,yy+sign*(ww/2-.07),mid,.26,.14,hi-lo,"frame")
                        box(front+side*.09,yy,mid+sign*((hi-lo)/2-.07),.26,ww,.14,"frame")
                    box(front+side*.12,yy,mid,.2,.1,hi-lo,"frame")
                    box(front+side*.21,yy,lo-.1,.62,ww+.45,.21,"trim")
        box(x,y,.22,w+.15,d+.15,.44,"trim")
        for f in range(floors):
            z0=f*h/floors;fh=h/floors;z=z0+fh/2;bays=3 if i==6 else max(2,int(w/4.4));bw=w/bays
            for side in (-1,1):
                yy=y+side*(d/2-.26);front=y+side*d/2
                for n in range(bays):
                    xx=x-w/2+(n+.5)*bw;garage=i==6 and f==0 and n==1 and side==1
                    door=garage or (i!=6 and f==0 and n==bays//2 and side==-1)
                    ww=min(8.0 if garage else (3.6 if door else 2.5),bw-.6);bottom=z0+.34 if door else z0+1.55
                    top=min(z0+fh-.35,bottom+(7.2 if garage else (5.9 if door else 3.0)));mid=(top+bottom)/2;hh=top-bottom
                    for sign in (-1,1): box(xx+sign*(bw+ww)/4,yy,z,(bw-ww)/2,.52,fh,k)
                    box(xx,yy,(z0+bottom)/2,ww,.52,bottom-z0,k)
                    box(xx,yy,(top+z0+fh)/2,ww,.52,z0+fh-top,k)
                    if not garage: box(xx,front-side*.32,mid,ww-.12,.12,hh-.10,"wood" if door else "curtain")
                    if not door: box(xx,front-side*.12,mid,ww-.28,.10,hh-.22,"glass")
                    for sign in (-1,1):
                        box(xx+sign*(ww/2-.07),front+side*.09,mid,.14,.26,hh,"frame")
                        box(xx,front+side*.09,mid+sign*(hh/2-.07),ww,.26,.14,"frame")
                    if door:
                        if not garage: box(xx+ww*.31,front+side*.2,mid-.4,.18,.23,.45,"yellow")
                        box(xx,front+side*.85,.19,ww+.7,1.6,.38,"trim")
                    else:
                        box(xx,front+side*.14,mid,.10,.20,hh,"frame")
                        box(xx,front+side*.14,mid,ww,.20,.10,"frame")
                        box(xx,front+side*.22,bottom-.1,ww+.5,.65,.21,"trim")
                        if (i+n+f)%3==0:
                            box(xx,front+side*.42,bottom+.10,ww*.65,.48,.38,"wood")
                            for q in (-.55,0,.55): cone(xx+q,front+side*.42,bottom+.30,.24,.10,.50,"leaf",7)
            if f>0: box(x,y,z0,w+.16,d+.16,.17,"trim")
        box(x,y,h+.14,w+.85,d+.8,.28,"trim")
        if i%3==0:
            vs,fs=B.parts.setdefault(M["roof"],([],[]));o=len(vs);a=w/2+.45;b=d/2+.45;z=h+.28;ridge=z+2.6
            vs.extend([(x-a,y-b,z),(x+a,y-b,z),(x,y-b,ridge),(x-a,y+b,z),(x+a,y+b,z),(x,y+b,ridge)])
            fs.extend(tuple(o+j for j in reversed(face)) for face in ((0,2,1),(3,4,5),(0,1,4,3),(0,3,5,2),(1,2,5,4)))
            box(x+w*.25,y,h+2,.8,.9,2.8,"brick")
        else:
            box(x,y,h+.37,w+.55,d+.55,.43,"roof")
            for side in (-1,1): box(x,y+side*(d/2-.12),h+.87,w,.32,.58,"trim")
            box(x-w*.22,y+d*.19,h+.98,2,1.4,1.25,"metal")
        for side in (-1,1): box(x+side*(w/2+.16),y-d/2-.2,h/2,.18,.18,h,"metal")
        box(x,y-d/2-.35,4.45,.42,.48,.5,"yellow")
        if i in (2,3,6,8):
            label={2:"SCHOOL",3:"TOWN SHOP",6:"AUTO REPAIR",8:"BAKERY"}[i]
            sy=y+d/2+.35 if i==6 else y-d/2-.35;zz=8.65 if i==6 else 5.65
            box(x,sy,zz,min(w-2,10),.42,1.5,"blue")
            text(label,(x,sy+(.24 if i==6 else -.24),zz),.88,"#fff2d4",rot=(math.pi/2,0,math.pi if i==6 else 0),extrude=.015)
        # Distinct entrance silhouettes and scale.
        if i==2:
            box(x,y-d/2-1.45,7.0,13,2.7,.4,"blue")
            for dx in (-5.6,5.6): box(x+dx,y-d/2-2.3,3.5,.38,.38,7,"trim")
            box(x,y-d/2-1.2,.24,12,2.4,.48,"trim")
        elif i in (3,8):
            for n in range(int(w/1.6)):
                box(x-w/2+.9+n*1.6,y-d/2-.9,6.35,1.58,1.7,.30,"blue" if n%2==0 else "white")
        elif i in (0,1,5,7,9,10,11):
            box(x,y-d/2-.85,5.7,min(w-2,6),1.5,.3,"roof")
            for dx in (-2.5,2.5): box(x+dx,y-d/2-1.35,2.8,.26,.26,5.6,"trim")
        if i==6:
            box(x,y,.46,w-.8,d-.8,.15,"concrete")
            # Raised roller shutter slats and header, not a sealed decorative rectangle.
            for j in range(5): box(x,y+d/2+.15,8.1+j*.24,8,.24,.22,"metal")
            box(x-8,y-2.8,3.15,5,1.3,.3,"wood")
            for dx in (-10,-6): box(x+dx,y-2.8,1.65,.35,.7,3,"metal")
            for z in (1.6,3.3,5.0): box(x+8,y-3.9,z,5,1.5,.23,"metal")
            for xx in (x+6.2,x+8,x+9.8): box(xx,y-3.9,3.85,1.25,1,.85,"red")
            for xx in (x-9,x-7.5,x-6): box(xx,y-2.8,3.65,.75,.6,.6,"blue")
            # Clock with hands on interior back wall.
            kclock=proplib.Kit("garage_clock")
            kclock.cyl(.76,.18,(0,0,0),"#e7dfc9",rot=(90,0,0),sides=24)
            kclock.box((.08,.08,.54),(0,.13,.17),"#29303a",rot=(0,35,0))
            kclock.box((.42,.08,.075),(.16,.14,0),"#29303a")
            kclock.root.location=(x,y-d/2+.55,6.65)
            box(x,y-1.2,8.8,7,.5,.18,"white")
            # Work stool.
            cone(x-5,y+1,.5,.4,.4,1.5,"metal",8);cone(x-5,y+1,2,.65,.65,.18,"blue",12)
    def bench(x,y):
        for dx in (-1.8,1.8):
            box(x+dx,y,.65,.35,.9,1.3,"metal");box(x+dx,y+.45,1.9,.20,.25,2.7,"metal")
        for dy in (-.35,0,.35): box(x,y+dy,1.35,4.7,.29,.22,"wood")
        for z in (2,2.4,2.8): box(x,y+.51,z,4.7,.19,.29,"wood")
    def bin_(x,y):
        cone(x,y,.05,.75,.84,2.05,"bin");cone(x,y,2.1,.93,.93,.18,"metal");box(x,y,2.36,.65,.18,.18,"black")
        for i in range(8):
            a=i*math.pi/4;box(x+.82*math.cos(a),y+.82*math.sin(a),1.05,.10,.13,1.65,"metal",i*45)
    def planter(x,y):
        cone(x,y,.04,1.3,1.3,.58,"trim");cone(x,y,.62,1.15,1.15,.08,"soil")
        for i in range(7):
            a=i*math.pi*2/7;xx=x+.65*math.cos(a);yy=y+.65*math.sin(a)
            cone(xx,yy,.68,.07,.04,.55,"leaf",6);cone(xx,yy,1.15,.23,.15,.18,("pink","yellow","white")[i%3],7)
    for x,y in [(-53,-12),(-18,-12),(14,12),(54,-12),(90,-12),(-54,48),(-18,48),(54,48),(90,48),(126,48)]: bin_(x,y)
    for x,y in [(-25,11.8),(12,48),(46,60),(-45,-44),(65,-23),(143,-37)]: bench(x,y)
    for x,y in [(-44,22),(-27,22),(12,53),(34,55),(46,55),(101,-15),(155,-38)]: planter(x,y)
    for x,y in [(-57,-16),(-22,-17),(56,-22),(88,57),(121,57),(-61,57)]:
        if not inside(x,y): _round_tree(B,x,y,.8,M["leaf"],M["wood"],rng)
    # Overhead electricity with cable sag, crossbars and insulators.
    for y in (-11.8,47.8):
        for x in (-68,-34,0,34,68,102,136):
            cone(x,y,.2,.39,.25,12,"wood",9);box(x,y,11.5,.3,3.2,.35,"metal")
            for q in (-1.1,0,1.1): cone(x,y+q,11.65,.18,.14,.38,"white",8)
        for x in (-68,-34,0,34,68,102):
            for q in (-1.1,0,1.1): cable("bo_power_cable",[(x+34*t/8,y+q,12-1.25*math.sin(math.pi*t/8)) for t in range(9)])
    # Park paths and planting.
    for x,y,w,h in [(36,55,22,3),(36,60,3,16),(30,64,15,3),(47,55,3,14)]:
        box(x,y,.018,w,h,.08,"concrete")
    for x,y in [(22,57),(27,61),(45,63),(51,58),(22,65),(48,67)]:
        if not inside(x,y): planter(x,y)
    # Market tables, produce, crates, signs and stools.
    for j,x in enumerate((-44,-36,-28)):
        for q in (-1.8,0,1.8):
            box(x+q,51.65,2.42,1.5,1.25,.5,"wood")
            for a in (-.42,0,.42):
                for b in (-.3,.3): cone(x+q+a,51.65+b,2.69,.17,.10,.25,("red","yellow","leaf")[j],9)
        box(x,50.7,4.3,3.5,.19,.75,"white");text(("FRUIT","BREAD","FISH")[j],(x,50.57,4.3),.52,"#263544",rot=(math.pi/2,0,0),extrude=.01)
        box(x+2,53.8,.65,1.1,1.1,1.3,"wood")
    for x,y in [(-44,15),(-36,15),(-28,15)]:
        for dx in (-1.9,1.9):
            for dy in (-1.2,1.2): box(x+dx,y+dy,1.1,.24,.24,2.2,"metal")
        box(x,y,2.2,4.6,3,.27,"wood")
    cone(-36,21,.1,2.8,2.4,.75,"trim");cone(-36,21,.85,1.5,1.5,2.4,"trim");cone(-36,21,3.25,.9,0,1.2,"metal")
    asset("bike",-58,49,.15,.8);asset("swing_set",36,68,0,.8)
    # Bus stop shelter.
    x,y=-36,-48
    for dx in (-4,4):
        for dy in (-1.6,1.6): box(x+dx,y+dy,2.7,.24,.24,5.4,"metal")
    box(x,y,5.5,9.2,4.2,.35,"blue");box(x,y+1.65,2.7,8,.14,4.8,"glass")
    bench(x,y+.7);bin_(x+5.6,y);box(x+6,y,2.5,.18,.18,5,"metal");box(x+6,y,4.8,1.5,.22,1.15,"blue")
    text("BUS",(x+6,y-.14,4.8),.55,"#ffffff",rot=(math.pi/2,0,0),extrude=.01)
    box(x-3.2,y+1.4,3.7,1.1,.15,1.5,"white")
    for z in (3.3,3.5,3.7,3.9): box(x-3.2,y+1.3,z,.8,.035,.04,"black")
    for x in range(61,85,4):
        box(x,-18,.025,.16,6,.035,"white");box(x+1.7,-20.7,.20,2.7,.32,.40,"yellow")
    box(83,48,1.65,2.7,1.6,3.3,"metal");box(83,47.14,2.15,2.25,.16,1.65,"frame");box(83,47.03,2.15,.85,.1,.8,"yellow")
    text("!",(83,46.96,2.15),.64,"#242e36",rot=(math.pi/2,0,0),extrude=.01)
    # Parked cars use native Kit wheels, sized to the actual parking bays.
    for n,x in enumerate((64,72,80)):
        y=-17.6;c=("blue","red","white")[n]
        box(x,y,1.15,3.0,5.3,1.5,c)
        box(x,y+.30,2.25,2.6,2.6,1.2,"glass")
        box(x,y+.30,2.91,2.65,2.65,.16,c)
        for dx in (-1.40,1.40):
            for dy in (-1.65,1.65):
                k=proplib.Kit("parked_wheel")
                k.cyl(.52,.35,(0,0,.52),"#222831",rot=(0,90,0),sides=16)
                k.root.location=(x+dx,y+dy,0)
        for dx in (-.95,.95):
            box(x+dx,y-2.67,1.30,.48,.08,.35,"white")
            box(x+dx,y+2.67,1.30,.48,.08,.35,"red")
    for x in (99,117):
        for z in (.1,.7,1.3): cone(x,-18,z,.75,.75,.55,"rubber",16)
    box(117,-16,2.1,4,1.5,.25,"wood")
    for dx in (-1.5,1.5): box(117+dx,-16,1,.3,1.1,2,"metal")
    box(117,-16,2.6,1.4,.9,.75,"red")
    # Court and hoop rings.
    box(144,-24,.035,28,20,.07,"court")
    for xx in (130,144,158): box(xx,-24,.083,.12,20,.03,"white")
    for yy in (-34,-14): box(144,yy,.083,28,.12,.03,"white")
    for i in range(32):
        a=i*math.pi*2/32;box(144+3*math.cos(a),-24+3*math.sin(a),.084,.6,.10,.03,"white",math.degrees(a)+90)
    for side in (-1,1):
        x=144+side*12;box(x,-24,4,.35,.35,8,"metal");box(x-side*1.2,-24,7.8,.25,3.4,2,"white")
        cable("bo_hoop",[(x-side*2.05+.67*math.cos(i*math.pi/12),-24+.67*math.sin(i*math.pi/12),7.1) for i in range(25)],.07)
    # Court fence with open north gate and visible hoop nets.
    for y in (-35.2,-12.8):
        for x in range(129,160,2):
            if y==-12.8 and 141<=x<=147: continue
            box(x,y,2.0,.12,.12,4,"metal")
        for x,w in ([(144,30)] if y==-35.2 else [(135,12),(153,12)]):
            for z in (.35,1.2,2.05,2.9,3.75): box(x,y,z,w,.065,.065,"metal")
    for x in (129,159):
        for y in range(-35,-12,2): box(x,y,2,.12,.12,4,"metal")
        for z in (.35,1.2,2.05,2.9,3.75): box(x,-24,z,.065,22,.065,"metal")
    for side in (-1,1):
        x=144+side*12-side*2.05
        for j in range(10):
            a=j*math.tau/10;b=(j+1)*math.tau/10
            cable("bo_net",[(x+.67*math.cos(a),-24+.67*math.sin(a),7.1),(x+.43*math.cos(b),-24+.43*math.sin(b),6.35)],.026)
    asset("bleachers",144,-40,.1,.7,180)
    for x,y in [(169,25),(169,31),(169,43),(169,49)]: box(x,y,.75,1.2,1.2,1.5,"wood");box(x,y,1.65,1.5,.14,.32,"yellow")
