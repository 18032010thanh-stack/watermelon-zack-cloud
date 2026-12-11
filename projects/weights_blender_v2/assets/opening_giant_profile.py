"""Editable camera-facing source-contour head for the fixed opening impact angle.

The two end poses are distinct mesh shape keys. The root follows the existing
giant head anchor while using the camera basis, so torso yaw is never doubled.
There are no raster images or image textures in this asset.
"""
from __future__ import annotations
import math
import bpy
from mathutils import Vector,Matrix
from bpy_extras.object_utils import world_to_camera_view
from . import rig_helpers as H

_CALIBRATION={
    195:((448.92605781555176,219.40126419067383),4.779051402956227),
    225:((633.2969284057617,257.0191812515259),5.04798273761061),
    261:((639.0605735778809,262.01311111450195),5.1386485702031806),
}

def _smooth(x):
    x=max(0,min(1,x));return x*x*(3-2*x)

def _sample(points,cyclic,steps=6):
    result=[];n=len(points)
    for i in range(n if cyclic else n-1):
        a,b,c,d=(Vector(points[(i+k)%n] if cyclic else points[max(0,min(n-1,i+k))]) for k in (-1,0,1,2))
        for j in range(steps):
            t=j/steps;v=.5*((2*b)+(-a+c)*t+(2*a-5*b+4*c-d)*t*t+(-a+3*b-3*c+d)*t*t*t);result.append(tuple(v))
    if not cyclic:result.append(tuple(points[-1]))
    return result

def _source_variant(x,y,frame,name):
    if frame==225:return x,y
    hair=('hair' in name or 'top rim' in name)
    if frame==195:
        xx=x-150;yy=y-35+.25*(x-630)
        if hair or name.startswith('neck'):
            yy+=max(0,min(1,(630-x)/70))*max(0,min(1,(y-170)/90))*40
        if hair and y<175:
            upper=(y-115)*.95+76+.10*(x-570)
            w=1-_smooth((y-155)/20);yy=yy*(1-w)+upper*w
        return xx,yy
    xx=x-50;yy=y-20+.12*(x-630)
    if hair and y<175:
        upper=(y-115)*.95+100;w=1-_smooth((y-155)/20);yy=yy*(1-w)+upper*w
    return xx,yy

def _basis(camera,origin):
    q=camera.rotation_euler.to_quaternion();right=q@Vector((1,0,0));up=q@Vector((0,1,0));normal=q@Vector((0,0,1))
    matrix=Matrix((right,up,normal)).transposed().to_4x4();matrix.translation=origin;return matrix

class _Builder:
    def __init__(self,rig,camera):
        self.rig=rig;self.camera=camera;self.keys=[];self.features={'always':[],'impact':[],'laugh':[]};self.mode='always'
        self.root=H.empty('C00 Giant source profile head',rig['root']);self.root.rotation_mode='QUATERNION'
        self.root['source']='Manual vector contours: supplied frames195,225,261';self.root['raster_images']=False
        self.volume_roots=list(rig['head_control'].children)
        self.focal=1920*camera.data.lens/camera.data.sensor_width
        q=camera.rotation_euler.to_quaternion();forward=q@Vector((0,0,-1))
        origin=rig['head_control'].matrix_world.translation-forward*.35
        self.root.matrix_world=_basis(camera,origin)
        p=world_to_camera_view(bpy.context.scene,camera,origin);actual=(p.x*1920,(1-p.y)*1080)
        self.anchor={};self.depth={}
        for frame,(old,depth) in _CALIBRATION.items():
            d=depth-.15
            self.anchor[frame]=(960+(old[0]-960)*depth/d,540+(old[1]-540)*depth/d);self.depth[frame]=d
        offset=(actual[0]-self.anchor[225][0],actual[1]-self.anchor[225][1])
        for frame in self.anchor:self.anchor[frame]=(self.anchor[frame][0]+offset[0],self.anchor[frame][1]+offset[1])
        self.ink=H.material('C00 source profile dark contour','#291c2b')
        self.materials={
            'ink':self.ink,'skin':H.material('C00 source profile warm face','#c69479'),
            'light':H.material('C00 source profile face light','#d7a584'),
            'shade':H.material('C00 source profile skin shade','#aa7568'),
            'hair':H.material('C00 source profile deep red hair','#78302b'),
            'hairshade':H.material('C00 source profile hair shadow','#5e2328'),
            'beard':H.material('C00 source profile red beard','#65272b'),
            'cream':H.material('C00 source profile cream rim','#f1d59d'),
        }

    def local(self,p,frame,name,layer):
        x,y=_source_variant(*p,frame,name);a=self.anchor[frame];unit=(self.depth[frame]-layer)/self.focal
        return ((x-a[0])*unit,(a[1]-y)*unit,layer)

    def mesh(self,name,pixels,faces,mat,depth):
        # Prototype layers were authored at depths4.94..4.83. Preserve their
        # relative depth around the head anchor, while each contour stays exact.
        layer=4.90-depth
        obj=H.mesh_object('C00.Profile.'+name,[self.local(p,225,name,layer) for p in pixels],faces,mat,self.root)
        solid=obj.modifiers.new('Small authored profile depth','SOLIDIFY');solid.thickness=.0007;solid.offset=-1
        obj.shape_key_add(name='Basis')
        pair=[]
        for frame,label in ((195,'Impact profile195'),(261,'Settled profile261')):
            key=obj.shape_key_add(name=label)
            for vertex,p in zip(key.data,pixels):vertex.co=self.local(p,frame,name,layer)
            key.value=0;pair.append(key)
        self.keys.append(pair);self.features[self.mode].append(obj);return obj

    def curve(self,name,pts,mat=None,radius=1.5,depth=4.895,cyclic=False):
        mat=mat or self.ink;centers=_sample(pts,cyclic,7);verts=[];n=len(centers)
        for j,p in enumerate(centers):
            prev=Vector(centers[(j-1)%n] if cyclic else centers[max(0,j-1)])
            nxt=Vector(centers[(j+1)%n] if cyclic else centers[min(n-1,j+1)])
            tangent=(nxt-prev).normalized();normal=Vector((-tangent.y,tangent.x))
            for side in (-1,1):verts.append(tuple(Vector(p)+normal*radius*side))
        faces=[(j*2,j*2+1,((j+1)%n)*2+1,((j+1)%n)*2) for j in range(n if cyclic else n-1)]
        return self.mesh(name,verts,faces,mat,depth)

    def poly(self,name,pts,mat,depth=4.90,outline=True,smooth=True):
        pixels=_sample(pts,True,6) if smooth else pts
        obj=self.mesh(name,pixels,[tuple(range(len(pixels)))],mat,depth)
        if outline:self.curve(name+' contour',pts,self.ink,2.0,depth-.003,True)
        return obj


def build_giant_opening_profile(rig,camera):
    b=_Builder(rig,camera);_draw(b)
    return {'root':b.root,'keys':b.keys,'features':b.features,'volume_roots':b.volume_roots,'rig':rig,'camera':camera,'weights':(0.,0.)}


def evaluate(profile,source_frame):
    f=float(source_frame);rig=profile['rig'];camera=profile['camera']
    for obj in profile['volume_roots']:H.set_visible(obj,False)
    H.set_visible(profile['root'],True)
    impact=1-_smooth((f-195)/22.);late=_smooth((f-225)/36.)
    for first,last in profile['keys']:first.value=impact;last.value=late
    for obj in profile['features']['impact']:H.set_visible(obj,f<206)
    for obj in profile['features']['laugh']:H.set_visible(obj,f>=206)
    q=camera.rotation_euler.to_quaternion();forward=q@Vector((0,0,-1))
    origin=rig['head_control'].matrix_world.translation-forward*.35
    profile['root'].matrix_world=_basis(camera,origin)
    profile['weights']=(impact,late)


def keyframe(profile,weights,frame):
    for first,last in profile['keys']:
        first.value=weights[0];last.value=weights[1]
        first.keyframe_insert(data_path='value',frame=frame);last.keyframe_insert(data_path='value',frame=frame)


def _draw(b):
    poly=b.poly;curve=b.curve
    ink=b.materials['ink'];skin=b.materials['skin'];light=b.materials['light'];shade=b.materials['shade']
    hair=b.materials['hair'];hairshade=b.materials['hairshade'];beard=b.materials['beard'];cream=b.materials['cream']

    poly('neck trapezius',[(558,260),(550,281),(526,316),(516,340),(535,350),(572,356),(590,382),
        (610,413),(632,423),(656,419),(682,407),(711,385),(713,358),(677,349),(645,336),(617,316),(591,290)],skin,4.94)
    poly('neck under jaw shadow',[(590,292),(617,317),(647,337),(679,350),(709,359),(706,379),(681,393),
        (654,401),(630,396),(611,379),(602,356)],shade,4.935,False)
    curve('neck long crease',[(624,353),(620,376),(619,397)],shade,1.2,4.927)
    poly('head and jaw silhouette',[(566,199),(571,248),(588,271),(593,292),(608,319),(633,339),(671,354),
        (706,363),(731,360),(746,347),(752,328),(752,300),(765,286),(774,276),(766,255),(756,236),
        (757,217),(751,185),(730,171),(680,179),(635,203),(608,224)],skin,4.92)
    poly('shaped red beard',[(627,252),(649,271),(669,287),(692,301),(715,313),(734,312),(751,299),
        (751,327),(747,345),(733,357),(711,362),(680,356),(650,347),(623,333),(605,314),(594,294),(596,279),(612,269)],beard,4.91)
    poly('front face plane',[(640,235),(670,220),(701,203),(726,184),(746,184),(754,215),(754,237),
        (767,264),(774,276),(767,286),(754,288),(747,301),(731,309),(715,310),(695,301),(674,287),(657,270)],skin,4.905,False)
    poly('nose light plane',[(741,219),(750,228),(753,242),(764,264),(771,275),(765,281),(754,282),
        (748,268),(748,249)],light,4.898,False)
    poly('flat top source hair',[(566,265),(562,243),(560,209),(561,175),(565,139),(571,116),(580,113),
        (587,119),(598,116),(608,122),(618,120),(631,126),(643,123),(655,129),(669,126),(682,132),
        (696,128),(709,133),(725,131),(741,136),(750,141),(752,160),(749,185),(736,189),(724,184),
        (706,201),(682,215),(661,226),(641,240),(632,258),(619,271),(597,285),(579,283)],hair,4.895)
    poly('hair deep middle plane',[(568,148),(603,155),(642,159),(682,162),(718,164),(744,170),(747,184),
        (725,184),(705,201),(679,216),(653,233),(636,251),(624,264),(606,276),(582,278),(571,255)],hairshade,4.890,False)
    curve('warm uneven top rim',[(573,116),(588,122),(605,123),(622,127),(638,129),(656,132),(672,131),
        (688,136),(707,136),(723,138),(742,141),(748,146)],cream,3.0,4.884)
    poly('ear outline',[(625,228),(615,232),(611,243),(614,259),(622,271),(634,276),(643,268),(646,254),
        (642,239),(634,230)],skin,4.875)
    curve('ear inner fold',[(631,238),(623,239),(620,248),(625,261),(633,267),(637,261),(633,253),(626,251)],shade,1.7,4.867)
    curve('ear upper ink',[(633,234),(624,232),(617,238)],ink,1.0,4.866)
    curve('forehead crease',[(713,205),(728,202),(741,208)],shade,1.2,4.880)
    b.mode='laugh'
    curve('heavy source eyebrow',[(709,223),(724,218),(738,225)],hairshade,3.0,4.875)
    poly('half closed eye white',[(713,238),(724,234),(736,239),(730,243),(718,243)],H.material('STUDY warm eye white','#dbcec0'),4.865,False)
    poly('narrow dark iris',[(723,235),(730,237),(729,243),(723,243)],ink,4.860,False)
    curve('upper eyelid',[(712,238),(724,234),(736,239)],ink,2.2,4.853)
    curve('lower eye crease',[(710,249),(720,253),(731,250)],shade,1.3,4.854)
    curve('outer eye wrinkles',[(702,240),(707,241)],shade,1.2,4.853)
    b.mode='always'
    curve('nose side ink',[(742,236),(746,252),(746,267),(741,277)],shade,1.4,4.852)
    curve('nostril and nose edge',[(754,285),(759,287),(764,284)],ink,1.3,4.851)
    curve('smile cheek crease',[(735,277),(731,289),(734,297)],shade,1.2,4.850)
    b.mode='laugh'
    poly('vertical laugh mouth',[(740,310),(750,303),(753,317),(750,333),(744,346),(738,338),(736,323)],H.material('STUDY mouth black','#2b1724'),4.850)
    poly('profile laugh teeth',[(741,312),(749,308),(750,318),(747,330),(741,327)],H.material('STUDY warm teeth','#f0debe'),4.842,False)
    curve('profile tooth row',[(741,319),(749,319)],shade,1.1,4.835)
    curve('profile lower tooth row',[(742,326),(747,326)],shade,1.0,4.834)

    b.mode='impact'
    curve('impact eyebrow',[(709,220),(724,214),(738,222)],hairshade,3.0,4.875)
    poly('impact open eye white',[(712,236),(722,229),(735,233),(737,238),(729,245),(717,242)],H.material('C00 impact eye white','#e8dbbf'),4.865,False)
    poly('impact open iris',[(722,231),(729,232),(731,238),(728,245),(722,243),(720,237)],ink,4.858,False)
    curve('impact upper eyelid',[(711,235),(723,229),(735,234)],ink,1.8,4.852)
    curve('impact closed mouth',[(744,311),(746,323)],hairshade,1.2,4.848)
    b.mode='always'
