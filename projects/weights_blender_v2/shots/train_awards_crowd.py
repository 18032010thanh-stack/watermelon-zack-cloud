"""Native, camera-specific grandstand geometry for source19033..19056.

Figures, tier steps, flags and sporting banners are authored mesh/curve
geometry. Flag flutter is saved as native deformation. No image is loaded.
"""
import math,random
import bpy
from assets.environment_helpers import Batch,Lines,material,collection,empty
from assets.characters import bake_pose,finalize_bake

SUPPORTED_RANGES=((19033,19057),)
def point(x,y,depth):return ((x-320)/160,depth,(180-y)/160)
def ease(x):x=max(0,min(1,x));return x*x*(3-2*x)

def build_scene():
    coll=collection('AWARD_CHEERING_CROWD');root=empty('Native cheering grandstand',coll)
    bg=Batch('Native blue sky',coll)
    bg.poly([point(x,y,3) for x,y in [(-1000,-1000),(2000,-1000),(2000,1000),(-1000,1000)]],material('Award sky blue','#3b82b9'));bg.finish()
    tier=Batch('Crowd grandstand seats and aisles',coll,root);people=Batch('Authored individual spectators',coll,root);lines=Lines('Spectator fine contours',coll)
    flagbatch=Batch('Individually waving cloth flags',coll,root);waves=[]
    ink=material('Crowd plum outlines','#3f3948');seats=material('Crowd blue seat','#547890');cream=material('Crowd stair cream','#c4c1b8');white=material('Crowd shirt white','#e1ded0');shadow=material('Crowd step shadow','#626178')
    shirts=[material('Crowd shirt '+str(i),c) for i,c in enumerate(('#dedecb','#4a94ab','#6aa98e','#b95e6a','#d4c28e','#47728e','#8e93a3','#8d718c','#d6b6a0','#48796a'))]
    skins=[material('Crowd skin '+str(i),c) for i,c in enumerate(('#dbc4ad','#bd9f8c','#d3b5a0','#a28170','#e0ccbb'))]
    hairs=[material('Crowd hair '+str(i),c) for i,c in enumerate(('#433f48','#746157','#b6a98c','#45464f','#927e6a'))]
    flagcolors=[(material('Flag blue','#496e96'),white,material('Flag gold','#c0ac63')),(material('Flag rose','#ac525e'),white,material('Flag teal','#648f85')),(material('Flag green','#587e71'),white,material('Flag navy','#3c5175'))]
    def poly(batch,points,mat,depth):batch.poly([point(x,y,depth) for x,y in points],mat)
    def stroke(points,width=.34,mat=ink,depth=0):lines.add([point(x,y,depth) for x,y in points],mat,width/160)
    def disc(batch,x,y,rx,ry,mat,depth,n=12):poly(batch,[(x+rx*math.cos(i*math.tau/n),y+ry*math.sin(i*math.tau/n)) for i in range(n)],mat,depth)
    def segment(batch,a,b,w,mat,depth):
        dx=b[0]-a[0];dy=b[1]-a[1];length=max(.001,math.hypot(dx,dy));nx=-dy/length*w/2;ny=dx/length*w/2
        poly(batch,[(a[0]+nx,a[1]+ny),(b[0]+nx,b[1]+ny),(b[0]-nx,b[1]-ny),(a[0]-nx,a[1]-ny)],mat,depth)
    poly(tier,[(-100,0),(740,-27),(740,650),(-100,650)],seats,1.7)
    for row in range(42):
        y=24+row*12.6
        poly(tier,[(-100,y),(740,y-29),(740,y-26),(-100,y+3)],shadow,1.65)
    for aisle in (0,1):
        for y in range(-20,620,5):
            center=(133-.155*y) if aisle==0 else (438-.12*y);width=(13+.035*y) if aisle==0 else (16+.052*y)
            poly(tier,[(center-width/2,y),(center+width/2,y-1),(center+width/2-.5,y+4),(center-width/2-.5,y+5)],cream,1.60)
            stroke([(center-width/2,y+4),(center+width/2,y+3)],.45,shadow,1.58)
    rng=random.Random(1903307);count=0
    for row in range(36):
        for col in range(65):
            x=-9+col*10.2+(row%2)*5.1+rng.uniform(-1.2,1.2);y=22+row*11.25-.033*x+rng.uniform(-1.0,1.0)
            if any(abs(x-center)<half+3 for center,half in [(133-.155*y,6.5+.0175*y),(438-.12*y,8+.026*y)]):continue
            s=rng.uniform(.88,1.10);depth=1.40-row*.024;skin=rng.choice(skins);hair=rng.choice(hairs);shirt=rng.choice(shirts);h=7.2*s
            # Legs and shirt have outlined, irregular silhouettes rather
            # than a repeated rectangular crowd texture.
            for side in (-1,1):
                segment(people,(x+side*2*s,y+h+9*s),(x+side*2.4*s,y+h+15*s),2.5*s,ink,depth+.01)
            body=[(x-4.1*s,y+4.9*s),(x-5*s,y+9.2*s),(x-3.5*s,y+17*s),(x+3.7*s,y+17*s),(x+5*s,y+9.2*s),(x+3.6*s,y+4.9*s)]
            poly(people,body,shirt,depth);stroke(body+[body[0]],.45,ink,depth-.003)
            raised=row<14 and rng.random()<.76 or rng.random()<.10
            for side in (-1,1):
                shoulder=(x+side*3.5*s,y+6.5*s)
                elbow=(x+side*(6.5 if raised else 5.6)*s,y+(2.5 if raised else 12)*s)
                wrist=(x+side*(7.6 if raised else 2.4)*s,y+(-3.3 if raised else 12.3)*s)
                for a,b in [(shoulder,elbow),(elbow,wrist)]:
                    segment(people,a,b,2.5*s,ink,depth-.006);segment(people,a,b,1.7*s,skin,depth-.010)
                sleeve=(shoulder[0]*.55+elbow[0]*.45,shoulder[1]*.55+elbow[1]*.45);segment(people,shoulder,sleeve,3.1*s,shirt,depth-.013)
                disc(people,*wrist,1.25*s,1.40*s,skin,depth-.017,8)
                if raised and side==1 and rng.random()<.59:
                    top=(wrist[0]+.6*s,wrist[1]-7.0*s);stroke([wrist,top],.38,ink,depth-.025)
                    w=6.5*s;hh=4.6*s;phase=rng.uniform(0,math.tau);colors=rng.choice(flagcolors)
                    for stripe,color in enumerate(colors):
                        coords=[(top[0],top[1]+hh*stripe/3),(top[0]+w,top[1]+hh*stripe/3-1.3*s),(top[0]+w,top[1]+hh*(stripe+1)/3-1.3*s),(top[0],top[1]+hh*(stripe+1)/3)]
                        start=len(flagbatch.vertices);poly(flagbatch,coords,color,depth-.03)
                        for index,(px,py) in enumerate(coords):waves.append((start+index,(px,py,depth-.03),(px-top[0])/w,phase))
            disc(people,x,y,3.4*s,4.2*s,ink,depth-.02)
            disc(people,x,y-.1*s,2.9*s,3.7*s,skin,depth-.024)
            poly(people,[(x-3.2*s,y),(x-3.6*s,y-2.5*s),(x-2.1*s,y-4.3*s),(x+1.8*s,y-4.5*s),(x+3.3*s,y-2.4*s),(x+3.2*s,y),(x+2*s,y-2.1*s),(x-.4*s,y-2.6*s),(x-2*s,y-1.7*s)],hair,depth-.03)
            if count%9==0:
                poly(people,[(x-3.4*s,y-1.7*s),(x-2.8*s,y-4*s),(x+2.8*s,y-4*s),(x+3.4*s,y-1.7*s)],shirts[(row+col)%len(shirts)],depth-.035)
                segment(people,(x-3.8*s,y-1.6*s),(x+3.8*s,y-1.6*s),.65*s,white,depth-.04)
            for side in (-1,1):disc(people,x+side*1.12*s,y+.20*s,.42*s,.36*s,ink,depth-.04,6)
            stroke([(x-.75*s,y+2.0*s),(x+.85*s,y+2.0*s)],.32,ink,depth-.042)
            stroke([(x-1.5*s,y+6.0*s),(x,y+7.4*s),(x+1.5*s,y+6.0*s)],.33,white,depth-.02)
            count+=1
    # Back handrail and floodlight mast behind the people.
    stroke([(-80,19),(740,-8)],1.7,cream,1.50)
    for x in (136,455):
        stroke([(x,-210),(x,14)],1.4,shadow,1.54)
        poly(tier,[(x+2,-90),(x+57,-91),(x+57,-69),(x+2,-68)],cream,1.52)
        for k in range(7):stroke([(x+4+k*7,-89),(x+4+k*7,-69)],.4,shadow,1.51)
    tier.finish();people.finish()
    for obj in lines.finish():obj.parent=root
    flags=flagbatch.finish()
    # Source three tall banners and their distinct athletic silhouettes.
    banners=Batch('Three sporting banners',coll,root);icons=Lines('Sport banner symbols',coll)
    blue=material('Banner navy','#23456b');gold=material('Banner warm gold','#c3aa4b');green=material('Banner forest','#416954');ivory=material('Banner symbol ivory','#e7e4ce')
    for i,(x,y,w,h,color) in enumerate([(12,195,45,225,blue),(284,188,46,231,gold),(578,179,50,240,green)]):
        poly(banners,[(x-3,y-3),(x+w+3,y-3),(x+w+3,y+h),(x-3,y+h)],ink,-.3)
        poly(banners,[(x,y),(x+w,y),(x+w,y+h),(x,y+h)],color,-.31)
        for yy in (y+67,y+72):poly(banners,[(x,yy),(x+w,yy),(x+w,yy+1.4),(x,yy+1.4)],ivory if i!=1 else ink,-.32)
        cx=x+w/2;cy=y+32;mat=ivory if i!=1 else ink
        def symbol(points,width=2.2):icons.add([point(cx+px,cy+py,-.34) for px,py in points],mat,width/160)
        disc(banners,cx,cy-10,2.6,3.0,mat,-.34,12)
        if i==0:
            symbol([(0,-6),(-3,3),(5,8)]);symbol([(-3,3),(-10,11),(-15,10)]);symbol([(-2,-3),(-8,0),(-10,-3)]);symbol([(-1,-4),(6,-7),(9,-11)])
        elif i==1:
            symbol([(0,-6),(0,9),(-3,19)]);symbol([(0,9),(4,19)]);symbol([(0,-4),(-7,-12),(-7,-19)]);symbol([(0,-4),(7,-12),(7,-19)]);symbol([(-11,-20),(11,-20)],1.8)
        else:
            symbol([(0,-6),(1,7),(-8,17)]);symbol([(1,7),(9,18)]);symbol([(0,-5),(-12,-10)]);symbol([(0,-5),(12,-10),(16,-15)]);symbol([(-16,-9),(18,-17)],1.3)
    banners.finish()
    for obj in icons.finish():obj.parent=root
    camera=bpy.data.objects.new('Source cheering camera',bpy.data.cameras.new('Source cheering camera'));coll.objects.link(camera);camera.location=(0,-10,0);camera.rotation_euler=(math.pi/2,0,0);camera.data.type='ORTHO';camera.data.ortho_scale=4.;camera.data.clip_start=.01;camera.data.clip_end=100
    rig={'objects':[root,*root.children_recursive,camera],'deform_meshes':[flags],'pose_cache':{}}
    ctx={'root':root,'flags':flags,'waves':waves,'camera':camera,'rig':rig,'spectator_count':count,'supported_ranges':SUPPORTED_RANGES}
    evaluate(ctx,19033);return ctx

def evaluate(ctx,frame):
    f=int(frame)
    if not 19033<=f<19057:raise ValueError('Outside cheering crowd source cut')
    t=f-19033;u=ease(t/23);ctx['root'].location.z=-45/160*u
    for index,(x,y,d),weight,phase in ctx['waves']:
        dx=weight*.75*math.sin(t*.36+phase);dy=weight*.85*math.sin(t*.31+phase+.8)
        ctx['flags'].data.vertices[index].co=point(x+dx,y+dy,d)
    ctx['flags'].data.update();bpy.context.view_layer.update()
    return {'frame':f,'spectators':ctx['spectator_count'],'visual_approved':False,'construction':'Native shallow crowd meshes, flag deformation and camera-specific grandstand'}
def bake(ctx,frame):bake_pose(ctx['rig'],frame)
def finalize(ctx):finalize_bake(ctx['rig'])
