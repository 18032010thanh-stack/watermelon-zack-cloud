"""Native geometry for the source's stone/weight demonstration (C06).

Flowers, craters, anatomical diagrams and impact frames are authored meshes and
curves. Nothing in this module reads images or the source video at render time.
"""
from __future__ import annotations
import math,random
import bpy
from mathutils import Vector
from assets.environment_helpers import Batch,Lines,collection,empty as env_empty,material as ematerial,rgb
from assets.environments import _branch_volume,_native_pigment
from assets.rig_helpers import empty,material,box,sphere,stroke,ellipse,patch,set_visible,mesh_object
from assets.characters import _children,build_cuff,mats,_face_y
from assets.rivals import _hand

STONE=(12.5,8.0,0.)
CUFF_HOLE=(.5,3.5)
TREE=(4.7,9.8)


def clamp(x,a=0.,b=1.):return max(a,min(b,x))
def smooth(x):x=clamp(x);return x*x*(3-2*x)


def _remove_old_tree(ctx):
    """Separate existing cherry faces so the training tree has one silhouette."""
    hidden=[];coll=ctx['environment']['collection']
    for obj in list(coll.objects):
        if obj.type=='MESH' and obj.name.startswith('ENV.Cottage.Structures'):
            keep=[];take=[]
            for face in obj.data.polygons:
                pts=[obj.data.vertices[i].co.copy() for i in face.vertices];mat=obj.data.materials[face.material_index]
                (take if mat.name.startswith('ENV.CourtCherry') else keep).append((pts,mat,face.use_smooth))
            for name,faces in ((obj.name,keep),('C06.HiddenOriginalCherry',take)):
                b=Batch(name,coll,obj.parent)
                for pts,mat,sm in faces:
                    b.poly(pts,mat)
                    if sm:b.smooth_faces.add(len(b.faces)-1)
                new=b.finish()
                if name==obj.name:
                    old=obj.data;obj.data=new.data;bpy.data.objects.remove(new,do_unlink=True)
                else:hidden.append(new)
        elif obj.type=='CURVE' and any(m and m.name.startswith('ENV.CourtCherry') for m in obj.data.materials):hidden.append(obj)
    return hidden


def _training_layout(ctx,coll,root):
    """Open the mountain side of the courtyard; retain a native forest west."""
    obj=ctx['environment']['structures'];old=obj.data;keep=[];forest=Batch('C06.WestBambooForest',coll,root)
    for face in old.polygons:
        mat=old.materials[face.material_index];pts=[old.vertices[i].co.copy() for i in face.vertices]
        if mat.name.startswith(('ENV.CottageStackedWood','ENV.CottageSplitWood')):continue
        if all(4.70<p.x<4.95 and 8.20<p.y<8.5 and p.z<2.4 for p in pts):continue
        if mat.name.startswith('ENV.CourtBamboo'):
            forest.poly([(p.x-17,p.y,p.z) for p in pts],mat);continue
        if mat.name.startswith(('ENV.Cottage','ENV.MossyThatch','ENV.Thatch','ENV.RoofMoss','ENV.CourtWood','ENV.CourtStraw','ENV.WarmShoji')):
            pts=[Vector((p.x,8+(p.y-8)*.25 if p.y>8 else p.y,p.z)) for p in pts]
        keep.append((pts,mat,face.use_smooth))
    b=Batch('C06.TrainingCottageLayout',ctx['environment']['collection'],obj.parent)
    for pts,mat,sm in keep:
        b.poly(pts,mat)
        if sm:b.smooth_faces.add(len(b.faces)-1)
    replacement=b.finish();obj.data=replacement.data;bpy.data.objects.remove(replacement,do_unlink=True);forest.finish()
    for obj in list(ctx['environment']['collection'].objects):
        if obj.type!='CURVE':continue
        if any(m and m.name.startswith('ENV.CottageSplitWood') for m in obj.data.materials):
            bpy.data.objects.remove(obj,do_unlink=True);continue
        if any(m and m.name.startswith('ENV.CourtBamboo') for m in obj.data.materials):obj.location.x-=17
        elif obj.name.startswith('ENV.Cottage.Ink'):
            for s in obj.data.splines:
                for point in s.points:
                    x,y,z,w=point.co
                    if -8.5<x<3.5 and 8<y<15 and z>.5:point.co=(x,8+(y-8)*.25,z,w)
    # Mountain layers and irregular cloud silhouettes are native mesh polygons.
    sky=Batch('C06.SourceSunsetCloudsAndMountains',coll,root);rng=random.Random(4710)
    for layer,(y,z0,col) in enumerate(((70,2.0,'#b194ac'),(62,.8,'#95819e'),(54,.05,'#777982'))):
        pts=[(-95,y,-3),(95,y,-3)]+[(x,y,z0+1.2*math.sin(x*.085+layer)+.55*math.sin(x*.19-layer)) for x in range(95,-96,-2)]
        sky.poly(pts,ematerial('C06.DistantMountain'+str(layer),col))
    cloudm=[ematerial('C06.CloudTone'+str(i),c) for i,c in enumerate(('#b786a6','#a8749d','#c791aa','#e6b3a3','#9a6c98'))]
    for i in range(32):
        x=rng.uniform(-65,78);z=rng.uniform(3,31);w=rng.uniform(5,22);h=rng.uniform(.35,1.25);pts=[]
        for j in range(35):
            t=j/34;xx=x-w+2*w*t;zz=z+h*math.sin(math.pi*t)**.6+.12*math.sin(j*.73+i)+.10*math.sin(j*1.5);pts.append((xx,78-i*.02,zz))
        for j in range(34,-1,-1):
            t=j/34;xx=x-w+2*w*t;zz=z-.23*h*math.sin(math.pi*t)+.09*math.sin(j*.48+i);pts.append((xx,78-i*.02,zz))
        sky.poly(pts,cloudm[i%len(cloudm)])
    sky.finish()
    front=ematerial('C06.WarmStoneFace','#b0a18d');side=ematerial('C06.PurpleStoneSide','#77728b');top=ematerial('C06.StoneTop','#a0a18b')
    _native_pigment([front,side,top],26,.76,(2.4,2.4,1.0))
    for ob in ctx['environment']['monolith_objects']:
        if ob.type!='MESH':continue
        for i,mat in enumerate(ob.data.materials):
            if mat.name=='ENV.MonolithGrey':ob.data.materials[i]=front
            elif mat.name=='ENV.MonolithShade':ob.data.materials[i]=side
            elif mat.name=='ENV.MonolithTop':ob.data.materials[i]=top
        if side not in list(ob.data.materials):ob.data.materials.append(side)
        if front not in list(ob.data.materials):ob.data.materials.append(front)
        side_idx=list(ob.data.materials).index(side);front_idx=list(ob.data.materials).index(front)
        for face in ob.data.polygons:
            mat=ob.data.materials[face.material_index]
            if mat==front and face.normal.x>.45:face.material_index=side_idx
            elif mat==side and face.normal.x<-.45:face.material_index=front_idx
        for v in ob.data.vertices:v.co.x-=.50*clamp(v.co.z/4.25)
        ob.data.update()
    outline=Lines('C06.MonolithAuthoredRim',coll,root);edge=ematerial('C06.StoneOutline','#554e65')
    ring=[(-1.45,-1.15),(1.15,-1.2),(1.65,-.72),(1.7,.8),(.95,1.35),(-1.3,1.3),(-1.7,.6),(-1.7,-.65)]
    for j in (0,1,2):
        x,y=ring[j];outline.add([(6.4+x*s-.50*z/4.25,8+y*s-.008,z) for z,s in ((0,1),(.6,1),(3.75,.93),(4.25,.73))],edge,.007)
    outline.add([(6.4+x*.73-.50,8+y*.73,4.253) for x,y in ring]+[(6.4+ring[0][0]*.73-.50,8+ring[0][1]*.73,4.253)],edge,.007)
    ctx['environment']['monolith_objects'].extend(outline.finish())


def _cherry(coll,root):
    rng=random.Random(4710);b=Batch('C06.CherryTrunkAndBranches',coll,root);ink=Lines('C06.CherryBarkLinework',coll,root)
    bark=ematerial('TrainingCherryBark','#4b3348');shade=ematerial('TrainingCherryShadow','#342b43');groove=ematerial('TrainingCherryGroove','#805167')
    paths=[[(0,0,0),(-.25,-.1,1.8),(.3,0,3),(-.2,.1,4.6),(.5,.4,6.1),(.1,.7,8.1)],
           [(.1,0,2.8),(-1.3,0,3.9),(-2.5,-.2,4.7),(-4.6,-.1,5.4),(-6.6,0,6.3)],
           [(-.1,.1,4.6),(-1.2,0,5.8),(-2.7,.2,6.7),(-4.1,.3,7.9)],
           [(.1,-.1,2.8),(1.5,.3,3.9),(2.3,.7,5.4),(3,.9,6.4)],
           [(.4,.3,5.8),(1.4,.9,6.9),(2.7,1.4,8)],
           [(-2.5,-.2,4.7),(-3.3,-.2,5.8),(-4.5,-.1,6.3)]]
    crown=[]
    for i,path in enumerate(paths):
        pts=[(TREE[0]+x,TREE[1]+y,z) for x,y,z in path]
        samples=_branch_volume(b,pts,.48 if i==0 else .25,bark,shade)
        ink.add([(p.x-.06,p.y-.19,p.z) for p in samples],groove,.009)
        for j in range(1,len(pts)):
            a=Vector(pts[j-1]);c=Vector(pts[j])
            for k in range(7):
                p=a.lerp(c,(k+.2)/7)
                if p.z<4.1:continue
                sign=-1 if (j+k+i)%2 else 1
                tip=p+Vector((sign*rng.uniform(.35,.85),-.03,rng.uniform(.25,.65)))
                ink.add([p,p.lerp(tip,.55)+Vector((0,0,-.07)),tip],bark,.014)
                crown.append(tip)
    b.finish();ink.finish()
    colors=[ematerial('C06.CherryBlossomTone'+str(i),c) for i,c in enumerate(('#ab507e','#bd6590','#d786a8','#e1a0b8','#8c426d','#c76b99'))]
    blooms=[Batch('C06.BloomLayer%02d'%i,coll,root) for i in range(10)]
    for i,center in enumerate(crown):
        batch=blooms[i%10];center=center+Vector((rng.uniform(-.22,.22),rng.uniform(-.35,.35),rng.uniform(-.15,.25)))
        w=rng.uniform(.42,.76);h=rng.uniform(.30,.53)
        for layer in range(3):
            pts=[]
            for j in range(24):
                a=j*math.tau/24;rr=1+.11*math.sin(j*2.37+i)+.07*math.sin(j*.8)
                pts.append((center.x+w*rr*math.cos(a)*(1-layer*.13),center.y-.06*layer,center.z+h*rr*math.sin(a)*(1-layer*.10)+layer*.07))
            batch.poly(pts,colors[(i+layer)%len(colors)])
        for flower in range(31):
            a=rng.random()*math.tau;rr=math.sqrt(rng.random());x=center.x+w*rr*math.cos(a);z=center.z+h*rr*math.sin(a);y=center.y-.20-rng.random()*.04
            r=rng.uniform(.022,.059)
            for petal in range(5):
                ang=petal*math.tau/5+rng.random()*.13;u=Vector((math.cos(ang),0,math.sin(ang)));v=Vector((-math.sin(ang),0,math.cos(ang)));p=Vector((x,y,z))
                batch.poly([p+u*r*.15,p+u*r*.7+v*r*.45,p+u*r*1.35,p+u*r*.7-v*r*.45],colors[(i+flower+petal)%4])
    return [b.finish() for b in blooms]


def _ground_and_holes(ctx,coll,root):
    """Replace the large flat ground top by a mesh with actual pit openings."""
    obj=ctx['environment']['structures'];old=obj.data;keep=[]
    for face in old.polygons:
        pts=[old.vertices[i].co.copy() for i in face.vertices]
        if old.materials[face.material_index].name.startswith('ENV.CourtyardSoil') and max(p.z for p in pts)<.001 and face.area>100:continue
        if min(p.z for p in pts)>-.001 and max(p.z for p in pts)<.06:
            center=sum(pts,Vector())/len(pts)
            if ((center.x-CUFF_HOLE[0])/1.23)**2+((center.y-CUFF_HOLE[1])/1.13)**2<1.10 or ((center.x-STONE[0])/2.35)**2+((center.y-STONE[1])/1.88)**2<1.10:continue
        keep.append((pts,face.material_index,face.use_smooth))
    verts=[];faces=[]
    for pts,_,_ in keep:
        off=len(verts);verts.extend(pts);faces.append(tuple(range(off,off+len(pts))))
    mesh=bpy.data.meshes.new('C06.CourtyardWithoutGroundCap');mesh.from_pydata(verts,[],faces);mesh.update()
    for mat in old.materials:mesh.materials.append(mat)
    for face,(_,mi,sm) in zip(mesh.polygons,keep):face.material_index=mi;face.use_smooth=sm
    obj.data=mesh
    soil=next(m for m in old.materials if m.name.startswith('ENV.CourtyardSoil'))
    pits=[(CUFF_HOLE[0],CUFF_HOLE[1],1.18,1.08),(STONE[0],STONE[1],2.30,1.83)]
    xs=sorted(set([-27.5,27.5]+[x+s*rx for x,y,rx,ry in pits for s in (-1,1)]));ys=sorted(set([-15.5,29.5]+[y+s*ry for x,y,rx,ry in pits for s in (-1,1)]))
    b=Batch('C06.PuncturedCourtyardGround',coll,root)
    for xa,xb in zip(xs,xs[1:]):
        for ya,yb in zip(ys,ys[1:]):
            cx=(xa+xb)*.5;cy=(ya+yb)*.5
            if any(abs(cx-x)<rx and abs(cy-y)<ry for x,y,rx,ry in pits):continue
            b.poly([(xa,ya,0),(xb,ya,0),(xb,yb,0),(xa,yb,0)],soil)
    b.finish();covers=[];rim_objects=[];rng=random.Random(5512)
    side=[ematerial('C06.PitStratum'+str(i),c) for i,c in enumerate(('#a78473','#8b665f','#725466','#503c58','#3a3049'))]
    for idx,(x,y,rx,ry) in enumerate(pits):
        pit=Batch('C06.Crater%02d'%idx,coll,root);cover=Batch('C06.CraterCover%02d'%idx,coll,root);lines=Lines('C06.CraterCracks%02d'%idx,coll,root);n=48
        rings=[]
        jitter=[1+.035*math.sin(i*.73)+.025*math.sin(i*1.71)+rng.uniform(-.015,.015) for i in range(n)]
        outer=[]
        for i in range(n):
            a=i*math.tau/n;c=math.cos(a);s=math.sin(a);k=1/max(abs(c),abs(s));outer.append((x+rx*c*k,y+ry*s*k,0))
        for level,(factor,z) in enumerate(((1.,.008),(.91,-.12),(.76,-.36),(.60,-.67),(.42,-1.04))):
            ring=[(x+rx*factor*jitter[i]*math.cos(i*math.tau/n),y+ry*factor*jitter[i]*math.sin(i*math.tau/n),z) for i in range(n)];rings.append(ring)
        for j in range(n):
            k=(j+1)%n;pit.poly([outer[j],outer[k],rings[0][k],rings[0][j]],soil)
            for level in range(len(rings)-1):pit.poly([rings[level][j],rings[level][k],rings[level+1][k],rings[level+1][j]],side[level])
        pit.poly(rings[-1],side[-1]);cover.poly([(px,py,.020) for px,py,_ in rings[0]],soil)
        for j in range(13):
            a=j*math.tau/13+idx*.16;c=math.cos(a);s=math.sin(a);r0=1.1;r1=rng.uniform(1.5,2.3)
            lines.add([(x+rx*c*r0,y+ry*s*r0,.026),(x+rx*c*(r0+.3)+.1,y+ry*s*(r0+.3),.027),(x+rx*c*r1,y+ry*s*r1,.027)],side[2],.018)
        pit.finish();covers.append(cover.finish());rim_objects.extend(lines.finish())
    return covers,rim_objects


def _outlines(coll,root):
    ink=material('C06.AnatomicalChalk','#f0dcdf');figures=[]
    for n in range(3):
        figure=empty('C06.AnatomyFigure'+str(n),root);figures.append({'root':figure,'arms':[]})
        stroke('Chalk head',[(.12*math.cos(j*math.tau/32),0,1.72+.15*math.sin(j*math.tau/32)) for j in range(33)],ink,figure,.004)
        stroke('Chalk torso',[(x,0,z) for x,z in [(-.07,1.59),(-.23,1.51),(-.24,1.29),(-.17,.96),(-.18,.83),(.18,.83),(.17,.96),(.24,1.29),(.23,1.51),(.07,1.59)]],ink,figure,.004)
        stroke('Chalk spine',[(0,0,1.58),(0,0,.91)],ink,figure,.003)
        for j in range(5):
            z=1.39-j*.086;w=.19-j*.009
            stroke('Chalk ribs',[(-w,0,z+.025),(-w*.7,-.003,z-.012),(0,-.005,z-.025),(w*.7,-.003,z-.012),(w,0,z+.025)],ink,figure,.003)
        for side in (-1,1):
            stroke('Chalk pelvis',[(0,0,.94),(side*.17,0,.92),(side*.19,0,.80),(side*.05,0,.75)],ink,figure,.003)
            stroke('Chalk leg',[(side*.14,0,.81),(side*.12,0,.49),(side*.14,0,.37),(side*.15,0,.08),(side*.22,0,.03),(side*.10,0,.01),(side*.07,0,.09),(side*.07,0,.42),(side*.04,0,.80)],ink,figure,.003)
            arm=empty('Chalk arm control',figure,(side*.23,0,1.49));figures[-1]['arms'].append(arm)
            stroke('Chalk arm',[(0,0,0),(side*.05,0,-.13),(side*.07,0,-.30),(side*.06,0,-.52),(side*.03,0,-.57),(-side*.02,0,-.55),(0,0,-.31),(-side*.015,0,-.15),(0,0,0)],ink,arm,.003)
            ellipse('Chalk knee',side*.105,-.005,.44,.028,.035,ink,figure)
        for j in range(4):stroke('Chalk foot scan',[(x,-.01,.01+j*.008) for x in [-.32,-.16,0,.16,.32]],ink,figure,.002)
    return figures


def _insert_weight(ctx):
    root=empty('C06.WeightCloseup');skin=material('C06.InsertCreamSkin','#f5e8d4','#b19fc1');arm=box('C06.InsertForearm',(0,0,.40),(.125,.105,.80),skin,root,.035,.004)
    custom=mats();custom['metal']=material('C06.OliveWornIron','#69655d','#464352');custom['label']=material('C06.CuffRaisedLetter','#b3ab95')
    hand=_hand(root,'C06.InsertWeightedHand',skin,.9);cuff=build_cuff(root,'C06.Insert1000LB',custom,radius=.110,height=.14);cuff['root'].location.z=.08
    for obj in _children(cuff['root']):
        if obj.type=='FONT':obj.data.size*=1.42;obj.data.body='1000LB';obj.data.extrude=.0016
    other=_hand(None,'C06.LatchHand',skin,1.0)
    loose=build_cuff(None,'C06.FallingOneThousandPoundCuff',radius=.102,height=.12)
    return {'root':root,'hand':hand,'cuff':cuff,'other':other,'loose':loose}


def _flash(coll,cam):
    root=empty('C06.ImpactVectorFlash',cam);root.location=(0,0,-2)
    bg=material('C06.ImpactBackground','#20202f');fg=material('C06.ImpactInk','#e7ddbd');b=Batch('C06.VectorImpact',coll,root)
    def poly(pts,mat=fg,z=.01):b.poly([(x-960,540-y,z) for x,y in pts],mat)
    poly([(-100,-100),(2020,-100),(2020,1180),(-100,1180)],bg,0)
    rng=random.Random(5509);cx,cy=1080,858
    for i in range(42):
        a=i*math.tau/42;dist=rng.uniform(160,1500);w=rng.uniform(1,6)
        end=(cx+math.cos(a)*dist,cy+math.sin(a)*dist*.34)
        poly([(cx-w,cy),(end[0],end[1]),(cx+w,cy+3)])
    for i in range(32):
        x=cx+rng.uniform(-430,400);y=cy+rng.uniform(-360,-65);r=rng.uniform(8,17)
        poly([(x-r,y-r*.3),(x+r*.35,y-r),(x+r,y+r*.25),(x-r*.25,y+r)])
        poly([(x-1,y+r),(x+1,y+r),(cx+(x-cx)*.84,cy)])
    poly([(1120+52*math.cos(j*math.tau/40),710+52*math.sin(j*math.tau/40)) for j in range(40)])
    poly([(1099,750),(1147,751),(1168,794),(1141,826),(1096,804)])
    for pts in [[(1113,768),(1080,786),(1070,841),(1085,844),(1094,797),(1130,784)],[(1149,773),(1198,789),(1216,824),(1201,830),(1183,801),(1147,792)],[(1117,811),(1091,843),(1119,857),(1142,847),(1125,840),(1141,822)],[(1145,812),(1182,837),(1209,844),(1205,858),(1164,855),(1134,831)]]:poly(pts)
    b.finish();return {'root':root,'background':bg.node_tree.nodes.get('Emission'),'ink':fg.node_tree.nodes.get('Emission')}


def _reverse_porch(coll,cam):
    """Editable 2.5D porch cutaway matching the over-shoulder source view."""
    root=empty('C06.ReversePorchControl',cam);root.location=(0,0,-1.8)
    b=Batch('C06.ReversePorchTimberMesh',coll,root);lines=Lines('C06.ReversePorchGrain',coll,root)
    roof=material('C06.PorchUnderside','#51343d');beam=material('C06.PorchBeam','#6e473e');light=material('C06.PorchBeamEdge','#98674b');dark=material('C06.PorchBeamGrain','#402b38');floor=material('C06.PorchFloor','#8b5d4c')
    def points(pts,z=0):return [(x-960,540-y,z) for x,y in pts]
    contour=[(-100,-120),(2050,-120),(1530,45),(1370,20),(1260,75),(1150,92),(1085,130),(1020,111),(955,148),(858,137),(807,171),(725,135),(665,218),(532,296),(390,236),(308,308),(68,294),(-100,262)]
    front=points(contour,20);back=points(contour,-70);b.poly(front,roof)
    for i in range(len(front)):b.poly([front[i],front[(i+1)%len(front)],back[(i+1)%len(front)],back[i]],dark)
    b.poly(points([(0,-10),(115,0),(571,185),(525,220)],22),beam)
    b.poly(points([(380,225),(435,218),(468,983),(407,990)],24),beam)
    b.poly(points([(425,224),(441,221),(474,983),(459,987)],25),light)
    for j in range(5):lines.add(points([(386+j*8,250),(393+j*8,515),(407+j*8,760),(411+j*8,979)],26),dark,2.2 if j%2 else 1.1)
    b.poly(points([(-100,953),(430,918),(1050,1130),(-100,1130)],24),floor)
    for j in range(10):lines.add(points([(-100,958+j*18),(434,934+j*9),(920,1120+j*13)],26),light if j%3 else dark,2.4)
    b.finish();lines.finish()
    lantern=empty('C06.ReverseHangingLantern',root,(520-960,540-457,35));cream=material('C06.LanternRicePaper','#e6c77d');rib=material('C06.LanternRib','#76553b')
    sphere('C06.ReverseLanternVolume',(0,0,0),(64,99,45),cream,lantern,0,32,20)
    for yy in (-76,-48,-17,17,48,76):
        radius=64*math.sqrt(max(.1,1-(yy/102)**2));stroke('C06.LanternHorizontalRib',[(-radius,yy,40),(-radius*.5,yy,46),(0,yy,48),(radius*.5,yy,46),(radius,yy,40)],rib,lantern,2.4)
    for xx in (-35,0,35):stroke('C06.LanternVerticalRib',[(xx*.65,-91,27),(xx,-45,45),(xx,35,46),(xx*.65,92,27)],rib,lantern,1.7)
    stroke('C06.LanternSuspension',points([(516,186),(521,236),(520,358)],38),dark,root,2.3)
    return {'root':root}


def _fist_insert(coll,cam):
    """Source-view contour, extruded as native mesh, for the two contact inserts."""
    root=empty('C06.AuthoredContactInsert',cam);root.location=(0,0,-2)
    fist=empty('C06.ContactFistControl',root);stone=empty('C06.ContactStoneControl',root)
    cream=material('C06.ContactHandCream','#ffedcf');purple=material('C06.ContactHandRim','#b19ac6');ink=material('C06.ContactInk','#272034')
    def coords(points,z):return [(x-960,540-y,z) for x,y in points]
    def smooth_points(points,steps=5):
        out=[];n=len(points)
        for i in range(n):
            a=Vector(points[(i-1)%n]);b=Vector(points[i]);c=Vector(points[(i+1)%n]);d=Vector(points[(i+2)%n])
            for j in range(steps):
                t=j/steps;v=.5*((2*b)+(-a+c)*t+(2*a-5*b+4*c-d)*t*t+(-a+3*b-3*c+d)*t*t*t);out.append(tuple(v))
        return out
    contour=[(-120,536),(24,522),(170,513),(341,514),(500,481),(617,443),(709,439),(760,427),(803,446),(847,442),(893,425),(938,395),(989,384),(1033,395),(1064,426),(1074,476),(1078,559),(1077,608),(1081,664),(1074,730),(1057,794),(1020,831),(982,851),(940,858),(890,850),(855,891),(815,895),(792,843),(693,838),(583,837),(475,846),(383,874),(256,917),(122,943),(-21,977),(-120,983)]
    outline=smooth_points(contour);v=coords(outline,8)+coords(outline,-9);n=len(outline)
    faces=[tuple(range(n)),tuple(reversed(range(n,n*2)))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
    mesh_object('C06.SculptedFistAndForearm',v,faces,cream,fist);stroke('C06.FistContour',coords(outline,9),ink,fist,3.1,True)
    lower=[(-120,764),(55,875),(122,875),(229,824),(267,821),(337,756),(386,718),(437,750),(507,777),(584,770),(647,743),(681,674),(708,621),(736,625),(753,659),(742,712),(752,755),(814,787),(882,812),(900,841),(955,851),(1007,829),(983,873),(938,881),(884,881),(848,892),(813,883),(795,841),(667,836),(548,842),(470,853),(330,895),(177,936),(22,962),(-120,1011)]
    patch('C06.FistLavenderUnderside',coords(smooth_points(lower),10),purple,fist)
    patch('C06.FistKnuckleRim',coords([(1030,393),(1060,422),(1073,478),(1043,478),(1037,455),(1046,424)],10),purple,fist)
    patch('C06.FistKnuckleRim2',coords([(1047,591),(1076,582),(1079,611)],10),purple,fist)
    for pts in [[(735,542),(820,509),(944,455)],[(740,580),(860,564),(977,547)],[(742,625),(872,644),(977,645)],[(752,672),(875,711),(942,746)],[(793,841),(846,842)]]:
        stroke('C06.ContactFingerCrease',coords(pts,11),purple if pts[0][0]!=793 else ink,fist,1.05 if pts[0][0]!=793 else 2.5)
    stone_mat=ematerial('C06.ContactStoneSurface','#9c8b86',surface='stone')
    stone_pts=[(1135,-100),(1095,31),(1078,151),(1066,312),(1076,493),(1085,672),(1067,859),(1070,1110),(2040,1180),(2070,-100)]
    b=Batch('C06.ContactRockMesh',coll,stone);front=coords(stone_pts,1);back=coords(stone_pts,-90);b.poly(front,stone_mat)
    for i in range(len(front)):b.poly([front[i],front[(i+1)%len(front)],back[(i+1)%len(front)],back[i]],stone_mat)
    b.finish();stroke('C06.ContactRockOutline',coords(stone_pts[:8],4),ink,stone,3.5)
    grain=Batch('C06.ContactRockMineralGrain',coll,stone);rng=random.Random(4920);tones=[material('C06.RockSpeckle'+str(i),c) for i,c in enumerate(('#887976','#a7978f','#93817b'))]
    for i in range(2900):
        x=rng.uniform(1090,2030);y=rng.uniform(-70,1150);rx=rng.uniform(.6,3.1);ry=rng.uniform(1.1,7)
        grain.poly(coords([(x-rx,y-ry*.2),(x-rx*.1,y-ry),(x+rx,y+ry*.15),(x+rx*.1,y+ry)],5),tones[i%3])
    grain.finish();stroke('C06.ContactRockHairline',coords([(1609,752),(1645,824),(1680,918),(1712,973),(1692,1043),(1698,1142)],7),material('C06.RockCrack','#6b5874'),stone,4)
    ant=empty('C06.NativeAnt',root)
    dark=material('C06.AntInk','#302838')
    for y,r in ((0,8),(-15,7),(-31,10)):sphere('C06.AntBody',(0,y,15),(r,r*.7,4),dark,ant,0,16,8)
    for side in (-1,1):
        for j in range(3):stroke('C06.AntLeg',[(side*4,-7-j*7,16),(side*(15+j*2),-14-j*4,16),(side*(22+j*2),-5-j*6,16)],dark,ant,1)
        stroke('C06.AntAntenna',[(side*3,5,16),(side*6,17,16),(side*12,20,16)],dark,ant,1)
    return {'root':root,'fist':fist,'stone':stone,'ant':ant}


def _seed_hand_insert(coll,cam):
    """Native, extruded contour of the source's held-seed foreground hand.

    Its closed pose never opens into a release: the reviewed source keeps the
    seed between thumb and curled index while the hand lowers out of view.
    """
    root=empty('C06.AuthoredSeedHand',cam);root.location=(0,0,-1.7)
    skin=material('C06.SeedHandSkin','#c48261');shade=material('C06.SeedHandShade','#805e69');ink=material('C06.SeedHandInk','#211d32')
    def co(points,z):return [(x-960,540-y,z) for x,y in points]
    def smooth_path(points,closed=False,steps=5):
        result=[];n=len(points)
        for i in range(n if closed else n-1):
            a=Vector(points[(i-1)%n] if closed else points[max(0,i-1)]);b=Vector(points[i]);c=Vector(points[(i+1)%n]);d=Vector(points[(i+2)%n] if closed else points[min(n-1,i+2)])
            for j in range(steps):
                t=j/steps;result.append(tuple(.5*((2*b)+(-a+c)*t+(2*a-5*b+4*c-d)*t*t+(-a+3*b-3*c+d)*t*t*t)))
        if not closed:result.append(points[-1])
        return result
    contour=[(-130,317),(64,281),(181,239),(350,221),(482,198),(529,164),(560,128),(602,113),(644,111),(680,125),(709,147),(730,168),(754,167),(795,196),(820,238),(834,283),(862,305),(883,341),(894,381),(914,408),(931,452),(940,499),(933,539),(910,574),(875,606),(827,643),(774,671),(719,689),(673,681),(630,662),(591,644),(556,608),(527,568),(505,547),(468,537),(405,544),(325,540),(250,533),(182,537),(140,538),(101,526),(-130,565)]
    outline=smooth_path(contour,True);n=len(outline);verts=co(outline,12)+co(outline,-14);faces=[tuple(range(n)),tuple(reversed(range(n,2*n)))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
    mesh_object('C06.SeedHandVolume',verts,faces,skin,root);stroke('C06.SeedHandContour',co(outline,13),ink,root,4.4,True)
    shadow=[(-100,488),(50,465),(106,430),(135,389),(159,409),(168,454),(191,474),(230,471),(256,451),(285,459),(312,452),(329,457),(352,449),(389,463),(408,480),(456,498),(507,505),(532,526),(554,578),(586,616),(632,642),(679,660),(724,666),(752,647),(769,618),(800,598),(807,570),(796,552),(769,558),(741,596),(717,622),(674,630),(630,605),(610,565),(600,532),(576,507),(541,507),(512,518),(474,525),(406,536),(313,532),(220,524),(145,525),(102,517),(-100,548)]
    patch('C06.SeedHandUnderside',co(smooth_path(shadow,True),14),shade,root)
    crease=[(544,328),(550,352),(572,373),(606,391),(644,391),(675,373),(691,349),(691,326),(679,301),(655,276)]
    stroke('C06.SeedHandIndexCrease',co(smooth_path(crease),15),ink,root,4.4)
    patch('C06.SeedHandIndexShade',co(smooth_path([(549,330),(576,348),(596,373),(606,389),(642,389),(674,372),(688,349),(683,331),(657,309),(626,299)],True),14),shade,root)
    for pts,width in (([(730,170),(756,206),(778,254),(788,299),(823,325)],3.3), ([(830,326),(853,363),(866,401),(854,438),(821,467)],4.2), ([(887,403),(899,441),(897,485),(868,524),(831,553)],3.8), ([(918,485),(902,532),(869,571),(815,607),(775,628)],3.5), ([(553,432),(539,472),(535,518),(548,572),(579,607)],4.0)):
        stroke('C06.SeedHandFingerFold',co(smooth_path(pts),16),ink,root,width)
    seed=empty('C06.HeldSeedControl',root,(690-960,540-520,20));seed.rotation_euler.z=-.37
    seedmat=material('C06.HeldSeedShell','#bd8e66');spotmat=material('C06.HeldSeedSpots','#7b4c35')
    sphere('C06.HeldSeedVolume',(0,0,0),(101,67,17),seedmat,seed,0,32,20)
    stroke('C06.HeldSeedOutline',[(101*math.cos(i*math.tau/72),67*math.sin(i*math.tau/72),17) for i in range(73)],ink,seed,3.8)
    for i,(x,y,rx,ry,angle) in enumerate(((-58,22,11,6,-.2),(-29,39,12,7,.4),(22,36,9,6,.8),(56,14,12,7,.2),(-63,-12,9,6,.4),(-27,-8,12,7,-.3),(15,-22,10,7,.2),(46,-29,10,7,.6),(-23,-40,9,5,.1),(70,-9,8,5,-.5))):
        points=[]
        for j in range(15):
            t=j*math.tau/15;u=rx*math.cos(t);v=ry*math.sin(t);points.append((x+u*math.cos(angle)-v*math.sin(angle),y+u*math.sin(angle)+v*math.cos(angle),18))
        patch('C06.HeldSeedSpot'+str(i),points,spotmat,seed)
    return {'root':root,'seed':seed}


def _training_face(hero):
    head=hero['head_control'];ink=mats()['ink'];roots={}
    for mode in ('round','wince'):
        root=empty('C06.HeroEyes.'+mode,head);roots[mode]=root
        for side in (-1,1):
            x=side*.112;y=_face_y(x,.025)-.023
            if mode=='round':
                ellipse('C06.HeroRoundEye',x,y,.025,.060,.066,material('C06.EyeWhite','#e5e0e6'),root,.0035)
                ellipse('C06.HeroSmallPupil',x+side*.014,y-.006,.022,.010,.015,ink,root)
            else:stroke('C06.HeroWince',[(x-side*.028,y,.055),(x+side*.020,y,.027),(x-side*.028,y,-.002)],ink,root,.006)
    angry=empty('C06.AngerVein',head);roots['anger']=angry;red=material('C06.AngerRed','#c93f6f')
    for dx,dz in ((-1,1),(1,1),(-1,-1),(1,-1)):
        x=-.18;z=.17;stroke('C06.AngerMark',[(x+dx*.025,_face_y(x,z)-.016,z+dz*.008),(x+dx*.009,_face_y(x,z)-.018,z+dz*.009),(x+dx*.008,_face_y(x,z)-.016,z+dz*.025)],red,angry,.004)
    veins=empty('C06.NeckStrain',hero['root']);roots['veins']=veins
    shade=material('C06.NeckLavender','#a693b8')
    for side in (-1,1):stroke('C06.NeckTendon',[(side*.070,-.071,1.48),(side*.080,-.087,1.38),(side*.12,-.085,1.32)],shade,veins,.004)
    return roots


def _aura(coll,root):
    glow=bpy.data.materials.new('C06.TransparentGoldenAura');glow.use_nodes=True;n=glow.node_tree.nodes;n.clear();l=glow.node_tree.links
    out=n.new('ShaderNodeOutputMaterial');mixn=n.new('ShaderNodeMixShader');mixn.inputs[0].default_value=.018
    transparent=n.new('ShaderNodeBsdfTransparent');em=n.new('ShaderNodeEmission');em.inputs[0].default_value=(*rgb('#f8d8a5'),1);em.inputs[1].default_value=1
    l.new(transparent.outputs[0],mixn.inputs[1]);l.new(em.outputs[0],mixn.inputs[2]);l.new(mixn.outputs[0],out.inputs[0])
    aura=empty('C06.GoldenBeamRoot',root);b=Batch('C06.GoldenBeamSurface',coll,aura)
    for j in range(4):
        r=1.65+j*.47
        for i in range(32):
            a=i*math.tau/32;c=(i+1)*math.tau/32
            b.poly([(r*math.cos(a),r*math.sin(a),.03),(r*math.cos(c),r*math.sin(c),.03),(r*1.25*math.cos(c),r*1.25*math.sin(c),18),(r*1.25*math.cos(a),r*1.25*math.sin(a),18)],glow)
    b.finish();halos=[];white=material('C06.HaloWhite','#f0dde5')
    for j in range(7):
        control=empty('C06.HaloRingControl'+str(j),root);halos.append(control)
        stroke('C06.HaloWhiteRing',[(.43*math.cos(a*math.tau/64),.43*math.sin(a*math.tau/64),0) for a in range(65)],white,control,.005)
        stroke('C06.HaloSecondFineRing',[(.46*math.cos(a*math.tau/64),.46*math.sin(a*math.tau/64),.017) for a in range(65)],white,control,.0016)
    data=bpy.data.curves.new('C06.FourInchLabel','FONT');data.body='4 IN';data.size=.20;data.align_x='CENTER';data.extrude=.001
    text=bpy.data.objects.new('C06.FourInchLabel',data);coll.objects.link(text);text.parent=root;data.materials.append(white)
    return {'root':aura,'halos':halos,'text':text}


def build_extras(ctx):
    coll=collection('C06.NativeTrainingExtras');root=env_empty('C06.ExtrasRoot',coll)
    old_tree=_remove_old_tree(ctx);_training_layout(ctx,coll,root);blooms=_cherry(coll,root);covers,cracks=_ground_and_holes(ctx,coll,root)
    # The left bucket is tucked beside the well in the reverse source view.
    # Moving this editable prop leaves the walking corridor visible.
    for obj in ctx['well_objects']:
        if obj.type=='MESH':
            selected=set()
            for poly in obj.data.polygons:
                if all(-3.60<obj.data.vertices[i].co.x<-2.90 and -1.90<obj.data.vertices[i].co.y<-1.25 and obj.data.vertices[i].co.z<.75 for i in poly.vertices):selected.update(poly.vertices)
            for i in selected:obj.data.vertices[i].co.x-=.65
            obj.data.update()
        elif obj.type=='CURVE':
            for spline in obj.data.splines:
                if all(-3.60<p.co.x<-2.90 and -1.90<p.co.y<-1.25 and p.co.z<.75 for p in spline.points):
                    for p in spline.points:p.co.x-=.65
    diagrams=_outlines(coll,root);insert=_insert_weight(ctx);flash=_flash(coll,ctx['camera']);fist=_fist_insert(coll,ctx['camera']);face=_training_face(ctx['hero']);aura=_aura(coll,root);porch=_reverse_porch(coll,ctx['camera']);seed_hand=_seed_hand_insert(coll,ctx['camera'])
    # Empty meshes use a fixed topology, filled analytically from absolute time.
    rng=random.Random(5713);petal_count=650;petal_verts=[(0,0,0)]*(petal_count*4);petal_faces=[tuple(i*4+j for j in range(4)) for i in range(petal_count)]
    petals=mesh_object('C06.AirborneBlossoms',petal_verts,petal_faces,material('C06.FlyingPetalPink','#e7b2c4'),root)
    petal_data=[(rng.random(),rng.random(),rng.random(),rng.uniform(.025,.065),rng.random()*math.tau) for _ in range(petal_count)]
    for color in ('#f0c9cb','#d08faa','#bf739b','#e5d8bd'):petals.data.materials.append(material('C06.PetalTone'+color,color))
    for p in petals.data.polygons:p.material_index=p.index%5
    shadow=mesh_object('C06.HeroShadowOnStone',[(0,0,0)]*208,[tuple(range(24))]+[tuple(24+i*4+j for j in range(4)) for i in range(46)],material('C06.HeroStoneShadow','#62516b'),root)
    debris=Batch('C06.CuffImpactDebris',coll,root);debris_data=[]
    for i in range(60):
        size=rng.uniform(.05,.17);a=rng.random()*math.tau;v=rng.uniform(.6,3.0);z=rng.uniform(1.1,4.5);off=len(debris.vertices)
        debris.box((0,0,0),(size,size*.7,size*.55),ematerial('C06.FlyingStone'+str(i%3),('#8d6f69','#b28b75','#775a63')[i%3]))
        debris_data.append((off,len(debris.vertices),size,a,v,z))
    debris_obj=debris.finish();debris_base=[v.co.copy() for v in debris_obj.data.vertices]
    jar=empty('C06.MentorLiddedJar');sphere('C06.JarBody',(0,0,.40),(.29,.29,.41),material('C06.BrownJar','#a4775e','#70515a'),jar,.006,32,20)
    box('C06.JarLid',(0,0,.79),(.40,.40,.035),material('C06.JarLidBrown','#88614e'),jar,.10,.003)
    for z,r in ((.15,.22),(.67,.20)):
        stroke('C06.JarBand',[(r*math.cos(j*math.tau/32),r*math.sin(j*math.tau/32),z) for j in range(33)],material('C06.JarBandDark','#5c4046'),jar,.008)
    effects={'kind':'training_fx','root':root,'objects':_children(root),'deform_meshes':[petals,shadow,debris_obj],'pose_cache':{}}
    extra={'collection':coll,'root':root,'old_tree':old_tree,'blooms':blooms,'covers':covers,'cracks':cracks,'diagrams':diagrams,'insert':insert,'flash':flash,
           'petals':petals,'petal_data':petal_data,'shadow':shadow,'debris':debris_obj,'debris_data':debris_data,'debris_base':debris_base,'jar':jar,'effects':effects,'fist':fist,'face':face,'aura':aura,'reverse_porch':porch,'seed_hand':seed_hand}
    extra['objects']=list(coll.objects)+_children(root)+_children(insert['root'])+_children(insert['other']['root'])+_children(insert['loose']['root'])+_children(jar)+_children(fist['root'])+_children(flash['root'])
    return extra


def update_petals(extra,f,hero=None,cam=None):
    mesh=extra['petals'].data;strong=clamp((f-5509)/240);t=(f-4530)/30
    for i,(a,b,c,r,phase) in enumerate(extra['petal_data']):
        ang=phase+t*(.12+strong*.48);radius=1.4+4.0*a
        x=9.7+radius*math.cos(ang);y=6.4+radius*.64*math.sin(ang);z=(b*8+t*(.12+strong*.28))%8
        if f<5509:x=TREE[0]+(a-.5)*13;y=TREE[1]+(c-.5)*8;z=(b*8-t*.08)%8
        if 6348<=f<6432:x=CUFF_HOLE[0]+(a-.5)*6;y=CUFF_HOLE[1]+(c-.5)*5;z=.05+b*.1;r*=.20
        if hero is not None and cam is not None and 5773<=f<6114 and i<240:
            right=cam.rotation_euler.to_quaternion()@Vector((1,0,0));forward=cam.rotation_euler.to_quaternion()@Vector((0,0,-1));center=hero['root'].matrix_world.translation+Vector((0,0,1.72))+forward*.45
            angle=a*math.tau+t*.40;rr=1+(c-.5)*.14;p=center+right*(1.13*rr*math.cos(angle))+Vector((0,0,1.85*rr*math.sin(angle)))
            x,y,z=p
        angle=t*(1+c*2)+phase;u=Vector((math.cos(angle),math.sin(angle),.25))*r;v=Vector((-.2*math.sin(angle),.3*math.cos(angle),1))*r*.55;center=Vector((x,y,z))
        for j,point in enumerate((center-u,center+v,center+u,center-v*.75)):mesh.vertices[i*4+j].co=point
    mesh.update()


def update_debris(extra,f):
    t=max(0,(f-5509)/30);mesh=extra['debris'].data
    for start,end,size,a,v,vz in extra['debris_data']:
        elapsed=min(t,vz/4.905);x=CUFF_HOLE[0]+math.cos(a)*v*elapsed;y=CUFF_HOLE[1]+math.sin(a)*v*elapsed;z=max(size*.3,vz*t-4.905*t*t)
        if t>1.5 and math.hypot(x-CUFF_HOLE[0],y-CUFF_HOLE[1])<1.25:
            radius=1.25+size*1.6;x=CUFF_HOLE[0]+math.cos(a)*radius;y=CUFF_HOLE[1]+math.sin(a)*radius
        angle=min(t,1.0)*4;ca=math.cos(angle);sa=math.sin(angle)
        for j in range(start,end):
            p=extra['debris_base'][j];mesh.vertices[j].co=(x+p.x*ca-p.z*sa,y+p.y,z+p.x*sa+p.z*ca)
    mesh.update()


def update_shadow(extra,hero):
    """Project actual joint positions onto the stone's front using one light."""
    root=hero['root'].matrix_world;plane_y=6.39;light=Vector((6.8,.55,-.02));hero_y=hero['root'].matrix_world.translation.y
    def project(p):
        p=Vector(p);p.y=hero_y;return p+light*((plane_y-p.y)/light.y)
    head=hero['head_control'].matrix_world.translation;radius=.303*hero['root'].scale.x
    pts=[project(head+Vector((radius*math.cos(j*math.tau/24),0,radius*math.sin(j*math.tau/24)))) for j in range(24)]
    segments=[]
    for side in ('left','right'):
        jp=hero['joint_positions'][side]
        for a,b,r in (('shoulder','elbow',.065),('elbow','wrist',.047),('hip','knee',.085),('knee','ankle',.072)):
            segments.append((root@Vector(jp[a]),root@Vector(jp[b]),r))
    shoulder=root@Vector((0,0,1.2+hero['body'].location.z));hip=root@Vector((0,0,.67+hero['body'].location.z));segments.append((shoulder,hip,.205))
    for a,b,r in segments:
        a=project(a);b=project(b);d=b-a;side=Vector((-d.z,0,d.x)).normalized()*r
        pts.extend((a-side,a+side,b+side,b-side))
    # Degenerate unused quads preserve a fixed topology for editable mesh baking.
    while len(pts)<208:pts.append(pts[-1].copy())
    for v,p in zip(extra['shadow'].data.vertices,pts):v.co=p
    extra['shadow'].data.update()
