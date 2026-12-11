"""Native shallow geometry for the hand/metal-strip/boots inserts.

The two camera-dependent drawings are authored as editable meshes and
curves from observed source contours. No source image is loaded. The hand
and metal strip deform continuously and are baked as native shape keys.
"""
import math,random
import bpy
from mathutils import Vector
from assets import rig_helpers as H
from assets.characters import bake_pose,finalize_bake
from shots.train_wrist_insert import smooth

SUPPORTED_RANGES=((18995,19033),(19057,19091))
def ease(x):x=max(0,min(1,x));return x*x*(3-2*x)
def xyz(p,depth=0):return ((p[0]-320)/160,depth,(180-p[1])/160)
def shape(name,points,color,parent,depth=0,rounded=False,ink=.008):
    pts=smooth(points,5) if rounded else points
    obj=H.mesh_object(name,[xyz(p,depth) for p in pts],[tuple(range(len(pts)))],H.material(name+' color',color),parent)
    if ink:
        edge=H.stroke(name+' outline',[xyz(p,depth-.004) for p in pts],H.material('Award insert contour','#29242e'),obj,ink,True)
        for spline in edge.data.splines:
            for point in spline.bezier_points:point.handle_left_type=point.handle_right_type='VECTOR'
    return obj
def line(name,points,parent,color='#79727e',depth=-.025,width=.005):
    return H.stroke(name,[xyz(p,depth) for p in points],H.material(name+' color',color),parent,width)
def resample(points,n=96,rounded=True):
    pts=smooth(points,6) if rounded else points;lengths=[0.]
    for a,b in zip(pts,pts[1:]+pts[:1]):lengths.append(lengths[-1]+math.hypot(b[0]-a[0],b[1]-a[1]))
    result=[];j=0
    for i in range(n):
        distance=lengths[-1]*i/n
        while j+1<len(pts) and lengths[j+1]<distance:j+=1
        u=(distance-lengths[j])/max(1e-8,lengths[j+1]-lengths[j]);a=pts[j];b=pts[(j+1)%len(pts)]
        result.append((a[0]+(b[0]-a[0])*u,a[1]+(b[1]-a[1])*u))
    return result
def morph(name,closed,opened,color,parent,depth,rounded=True):
    a=resample(closed,rounded=rounded);b=resample(opened,rounded=rounded)
    obj=H.mesh_object(name,[xyz(p,depth) for p in a],[tuple(range(len(a)))],H.material(name+' color',color),parent)
    return {'object':obj,'a':a,'b':b,'depth':depth}
def morph_edge(name,closed,opened,parent,depth,rounded=True,width=2.6):
    a=resample(closed,rounded=rounded);b=resample(opened,rounded=rounded);count=len(a)
    faces=[(i*2,((i+1)%count)*2,((i+1)%count)*2+1,i*2+1) for i in range(count)]
    obj=H.mesh_object(name,[(0,0,0)]*(count*2),faces,H.material(name+' color','#29242e'),parent)
    return {'object':obj,'a':a,'b':b,'depth':depth,'outline_width':width}
def set_morph(item,u,expand=0):
    pts=[(a[0]+(b[0]-a[0])*u,a[1]+(b[1]-a[1])*u) for a,b in zip(item['a'],item['b'])]
    if 'outline_width' in item:
        for i,p in enumerate(pts):
            tangent=(Vector(pts[(i+1)%len(pts)])-Vector(pts[i-1])).normalized();normal=Vector((-tangent.y,tangent.x))*item['outline_width']/2
            item['object'].data.vertices[2*i].co=xyz(Vector(p)+normal,item['depth']);item['object'].data.vertices[2*i+1].co=xyz(Vector(p)-normal,item['depth'])
        item['object'].data.update();return
    for i,(v,p) in enumerate(zip(item['object'].data.vertices,pts)):
        before=Vector(pts[i-1]);after=Vector(pts[(i+1)%len(pts)]);t=(after-before).normalized();normal=Vector((-t.y,t.x))
        # The authored outline sits just behind the skin surface.
        q=Vector(p)+normal*expand;v.co=xyz(q,item['depth'])
    item['object'].data.update()
def soft_shadow(name,parent,box,depth):
    x,y,w,h=box;obj=shape(name,[(x-w/2,y-h/2),(x+w/2,y-h/2),(x+w/2,y+h/2),(x-w/2,y+h/2)],'#7c6c36',parent,depth,False,0)
    mat=obj.data.materials[0];n=mat.node_tree.nodes;l=mat.node_tree.links;em=next(v for v in n if v.bl_idname=='ShaderNodeEmission');out=next(v for v in n if v.bl_idname=='ShaderNodeOutputMaterial')
    tex=n.new('ShaderNodeTexCoord');sep=n.new('ShaderNodeSeparateXYZ');comb=n.new('ShaderNodeCombineXYZ');l.new(tex.outputs['Generated'],sep.inputs[0]);l.new(sep.outputs['X'],comb.inputs['X']);l.new(sep.outputs['Z'],comb.inputs['Z'])
    dist=n.new('ShaderNodeVectorMath');dist.operation='DISTANCE';dist.inputs[1].default_value=(.5,0,.5);l.new(comb.outputs[0],dist.inputs[0])
    ramp=n.new('ShaderNodeValToRGB');ramp.color_ramp.elements[0].position=.28;ramp.color_ramp.elements[0].color=(.58,.58,.58,1);ramp.color_ramp.elements[1].position=.52;ramp.color_ramp.elements[1].color=(0,0,0,1)
    l.new(dist.outputs['Value'],ramp.inputs[0]);mix=n.new('ShaderNodeMixShader');clear=n.new('ShaderNodeBsdfTransparent');l.new(ramp.outputs['Color'],mix.inputs[0]);l.new(clear.outputs[0],mix.inputs[1]);l.new(em.outputs[0],mix.inputs[2]);l.new(mix.outputs[0],out.inputs['Surface']);return obj
def boots_close(parent):
    cream='#e7dfc8';lavender='#aaa4b6';dark='#282630'
    left=[(101,-80),(183,-80),(182,32),(175,79),(192,112),(212,144),(182,175),(151,205),(121,222),(40,224),(14,211),(16,190),(34,163),(64,133),(88,111),(94,77)]
    right=[(463,-60),(552,-60),(554,16),(552,51),(553,99),(573,125),(607,158),(629,188),(625,210),(594,226),(532,224),(494,199),(464,163),(445,130),(444,107),(453,62)]
    shape('Left cream boot black sole',[(22,192),(200,150),(202,178),(139,239),(21,239),(10,231)],dark,parent,.38,True,.010)
    shape('Right cream boot black sole',[(442,135),(494,199),(532,222),(628,210),(638,226),(629,241),(527,241),(480,196)],dark,parent,.38,True,.010)
    shape('Left cream boot upper',left,cream,parent,.30,True,.010)
    shape('Right cream boot upper',right,cream,parent,.30,True,.010)
    shape('Left cream boot shaded edge',[(101,-40),(113,-40),(111,60),(105,110),(83,135),(42,171),(25,202),(45,219),(18,211),(17,191),(36,163),(67,131),(90,111)],lavender,parent,.28,True,0)
    shape('Right cream boot shaded edge',[(462,-40),(472,-40),(468,70),(460,106),(460,127),(485,169),(520,204),(546,222),(532,224),(494,199),(464,163),(445,130),(445,107)],lavender,parent,.28,True,0)
    for i,pts in enumerate([[(91,109),(113,104),(143,109)],[(83,117),(110,111),(146,116)],[(76,126),(105,117),(145,123)],[(67,137),(97,125),(133,128)],[(487,106),(504,101),(535,105)],[(490,115),(512,109),(539,114)],[(496,123),(519,118),(547,125)],[(504,132),(530,128),(554,136)]]):line('Cream boot upper crease '+str(i),pts,parent,depth=.26,width=.006)
    shape('Left boot small ankle fold',[(111,78),(127,75),(113,92)],'#8b8491',parent,.25,False,0)
    shape('Right boot small ankle fold',[(490,82),(507,76),(491,97)],'#8b8491',parent,.25,False,0)
def build_scene():
    root=H.empty('Award metal strip authored scene');front=H.empty('Front boots and podium',root);top=H.empty('Overhead boots and podium',root)
    shape('Front distant green field',[(-300,-300),(940,-300),(940,450),(-300,450)],'#789d53',front,1,False,0)
    shape('Front podium gold top',[(-300,96),(940,96),(940,345),(-300,345)],'#eac52b',front,.8,False,.007)
    shape('Front podium blue lip',[(-300,345),(940,345),(940,450),(-300,450)],'#275187',front,.78,False,0)
    for i,y in enumerate((145,195,245,295)):line('Podium subtle wood line '+str(i),[(-300,y),(940,y-7)],front,'#edcf49',.76,.003)
    shape('Front boot broad shadow',[(-100,170),(57,157),(217,228),(183,261),(-100,274)],'#bba13e',front,.75,True,0)
    shape('Right boot broad shadow',[(453,120),(621,207),(730,252),(522,261),(356,172)],'#b59a3d',front,.74,True,0)
    boots_close(front)
    moving=H.empty('Hand and released strip',root)
    closed=[(-80,-55),(144,-55),(213,0),(277,35),(313,43),(328,61),(331,86),(326,114),(312,127),(320,148),(331,163),(330,182),(319,190),(306,197),(287,199),(276,205),(255,207),(242,202),(232,206),(217,204),(209,190),(204,171),(184,148),(171,121),(154,90),(137,69),(100,48),(55,36),(5,9)]
    opened=[(-80,-55),(184,-55),(236,-9),(273,2),(301,17),(325,40),(350,57),(376,75),(401,96),(425,113),(436,127),(438,138),(445,151),(444,162),(438,174),(426,178),(414,174),(405,187),(393,192),(378,184),(356,166),(323,145),(291,128),(271,118),(248,110),(231,100),(219,106),(219,125),(229,147),(241,174),(241,188),(233,200),(219,202),(207,195),(201,179),(191,158),(181,136),(162,115),(145,91),(128,67),(105,45),(59,19)]
    hand_outline=morph_edge('Hero hand continuous outer ink',closed,opened,moving,-.62,width=3.0)
    hand=morph('Hero hand continuous white skin',closed,opened,'#f8f4f2',moving,-.41)
    shade=morph('Hero hand soft lavender edge',[(12,2),(59,35),(101,49),(143,77),(170,125),(185,150),(204,170),(212,198),(232,201),(223,190),(218,168),(198,144),(179,112),(152,71),(109,41),(55,21)],[(11,-13),(59,18),(103,44),(130,74),(158,113),(180,139),(198,183),(205,198),(221,200),(211,190),(206,171),(187,128),(168,105),(144,75),(111,39),(57,10)],'#b8aec6',moving,-.43)
    hole=H.empty('Closed hand thumb opening',moving)
    shape('Thumb opening lavender fold',[(244,122),(253,133),(260,140),(271,146),(275,170),(252,170),(239,157)],'#ada2bc',hole,-.46,True,.008)
    shape('Thumb opening gold sliver',[(244,127),(247,140),(240,147)],'#dfbc35',hole,-.48,False,.005)
    shape('Closed curled index fingertip',[(310,65),(322,73),(327,88),(325,102),(319,115),(309,111),(304,96)],'#f8f4f2',hole,-.48,True,.008)
    shape('Closed curled little fingertip',[(315,146),(328,157),(331,174),(325,186),(313,190),(302,184),(302,169)],'#f8f4f2',hole,-.48,True,.008)
    for i,pts in enumerate([[(244,123),(239,140),(240,157),(246,177),(249,193),(241,202)],[(269,147),(277,166),(281,187),(276,201)],[(299,130),(306,152),(307,172),(304,192)],[(303,70),(309,64),(316,66)],[(288,54),(304,57),(313,62)]]):line('Closed finger seam '+str(i),pts,hole,'#51424e',-.51,.006)
    for i,pts in enumerate([[(211,19),(234,41),(270,60),(291,81)],[(216,26),(233,55),(256,79)],[(220,36),(234,69),(246,87)]]):line('Closed back of hand fine line '+str(i),pts,hole,'#d8cfd1',-.51,.002)
    creases=H.empty('Open extended finger creases',moving)
    for i,pts in enumerate([[(276,44),(304,61),(325,81),(349,95),(366,109),(391,125),(419,150)],[(296,27),(327,47),(350,66),(373,81),(397,101),(428,125)],[(231,8),(258,12),(275,21)],[(214,174),(218,183),(232,181)]]):line('Open hand crease '+str(i),pts,creases,'#57414e',-.47,.004)
    for i,pts in enumerate([[(215,158),(226,156),(236,164),(238,180),(231,190),(220,191),(211,179),(208,168)],[(383,146),(394,146),(405,155),(409,167),(401,178),(389,176),(379,164)],[(415,133),(426,133),(437,143),(440,154),(431,161),(422,155)],[(424,116),(432,120),(437,127),(434,135),(426,131)]]):shape('Open hand nail '+str(i),pts,'#eee6e6',creases,-.50,True,.0037)
    for i,pts in enumerate([[(291,58),(313,81),(340,98),(368,113),(389,138)],[(303,36),(328,56),(356,74),(387,92),(414,113)],[(273,16),(285,20),(297,29)]]):line('Open separated finger boundary '+str(i),pts,creases,'#51424e',-.52,.006)
    strip_a=[(306,112),(333,121),(372,118),(401,106),(407,75),(412,75),(414,144),(392,155),(350,158),(320,148),(305,135)]
    strip_b=[(312,195),(370,178),(429,166),(485,156),(529,151),(532,184),(480,191),(424,202),(369,215),(312,228)]
    strip_outline=morph_edge('Metal strip continuous outline',strip_a,strip_b,moving,-.16,False,width=2.8)
    strip=morph('Metal strip patterned face',strip_a,strip_b,'#a49d93',moving,-.12,False)
    mat=strip['object'].data.materials[0];n=mat.node_tree.nodes;l=mat.node_tree.links;em=next(v for v in n if v.bl_idname=='ShaderNodeEmission');tex=n.new('ShaderNodeTexNoise');tex.inputs['Scale'].default_value=4.;tex.inputs['Detail'].default_value=1;coord=n.new('ShaderNodeTexCoord');l.new(coord.outputs['Object'],tex.inputs['Vector']);ramp=n.new('ShaderNodeValToRGB');ramp.color_ramp.interpolation='CONSTANT'
    for element,color,pos in [(ramp.color_ramp.elements[0],'#847b94',.30),(ramp.color_ramp.elements[1],'#c4ba9f',.40)]:element.position=pos;element.color=H.rgba(color)
    e=ramp.color_ramp.elements.new(.59);e.color=H.rgba('#c8b547');l.new(tex.outputs['Fac'],ramp.inputs[0]);l.new(ramp.outputs[0],em.inputs['Color'])
    shadow=soft_shadow('Falling strip soft shadow',moving,(254,247,145,61),.25)
    # Separate observed overhead composition, still native editable geometry.
    shape('Overhead gold podium',[(-300,-300),(940,-300),(940,480),(-300,480)],'#ebc526',top,1,False,0)
    shape('Overhead blue podium rim',[(-200,398),(840,190),(840,216),(-200,424)],'#214b83',top,.8,False,0)
    shape('Overhead cream podium front',[(-200,424),(840,216),(840,700),(-200,700)],'#d4c4b3',top,.81,False,0)
    for i in range(5):line('Overhead fine wood grain '+str(i),[(-100,70+i*58),(750,-100+i*58)],top,'#efd246',.78,.003)
    topboots=H.empty('Overhead boots continuous camera shift',top)
    for i,points in enumerate([
      [(118,-50),(181,-50),(187,19),(198,44),(200,88),(200,124),(204,157),(202,180),(192,194),(169,199),(147,190),(135,170),(131,129),(129,90),(128,57),(124,31)],
      [(337,-50),(391,-50),(391,-4),(389,22),(400,53),(415,77),(436,106),(444,128),(441,146),(430,153),(410,151),(391,138),(380,121),(363,92),(348,60),(331,33),(328,17)]
    ]):
        sole=([(129,147),(200,147),(204,210),(140,214),(134,197)] if i==0 else [(327,25),(362,87),(393,159),(398,172),(451,158),(448,143),(410,149)])
        shape('Overhead boot sole '+str(i),sole,'#2d2933',topboots,.35,False,.009)
        shape('Overhead cream boot '+str(i),points,'#e5ddc7',topboots,.30,True,.009)
    shape('Overhead left boot shaded edge',[(119,-30),(128,-30),(137,31),(139,91),(139,144),(146,182),(155,194),(138,182),(131,152),(128,90),(125,31)],'#aaa2b5',topboots,.28,True,0)
    shape('Overhead right boot shaded edge',[(337,-30),(347,-30),(338,19),(355,56),(378,98),(393,129),(413,149),(402,148),(387,133),(364,95),(348,64),(331,33),(328,17)],'#aaa2b5',topboots,.28,True,0)
    for i,pts in enumerate([[(147,80),(162,77),(183,78)],[(146,93),(161,90),(183,91)],[(146,106),(162,102),(183,102)],[(145,119),(161,115),(183,116)],[(143,146),(165,135),(191,157)],[(352,43),(368,38),(383,39)],[(360,55),(374,50),(390,51)],[(367,68),(383,63),(399,64)],[(374,82),(389,76),(406,77)],[(384,111),(403,93),(432,109)],[(129,23),(154,31),(182,20)]]):line('Overhead boot seam '+str(i),pts,topboots,'#9c929b',.26,.007)
    shape('Overhead left ankle fold',[(150,62),(164,61),(151,75)],'#9c929b',topboots,.25,False,0)
    shape('Overhead right ankle fold',[(358,27),(371,25),(360,36)],'#9c929b',topboots,.25,False,0)
    shape('Overhead left boot long cast shadow',[(-60,-100),(65,-70),(129,6),(138,148),(128,230),(-60,318)],'#b9a047',top,.50,False,0)
    shape('Overhead right boot long cast shadow',[(214,-60),(331,-20),(330,27),(366,94),(388,146),(418,155),(388,150),(330,91),(295,23)],'#b39a43',top,.51,False,0)
    topstrip=shape('Overhead released metal strip',[(266,272),(362,255),(366,273),(270,290)],'#a49d93',top,.10,False,.010);topstrip.data.materials[0]=mat
    top_shadow=soft_shadow('Overhead falling strip shadow',top,(314,303,120,35),.40)
    cam=bpy.data.objects.new('Award insert camera',bpy.data.cameras.new('Award insert camera'));bpy.context.scene.collection.objects.link(cam);cam.location=(0,-10,0);cam.rotation_euler=(math.pi/2,0,0);cam.data.type='ORTHO';cam.data.ortho_scale=4.;cam.data.clip_start=.01;cam.data.clip_end=100
    cam.data.dof.use_dof=True;cam.data.dof.focus_distance=9.59;cam.data.dof.aperture_fstop=5.6
    morphs=[hand_outline,hand,shade,strip_outline,strip]
    rig={'objects':[root,*root.children_recursive,cam],'deform_meshes':[m['object'] for m in morphs],'pose_cache':{}}
    ctx={'camera':cam,'root':root,'front':front,'moving':moving,'top':top,'topboots':topboots,'hand':hand,'hand_outline':hand_outline,'shade':shade,'strip':strip,'strip_outline':strip_outline,'hole':hole,'creases':creases,'shadow':shadow,'topstrip':topstrip,'top_shadow':top_shadow,'rig':rig,'supported_ranges':SUPPORTED_RANGES}
    evaluate(ctx,18995);return ctx
def evaluate(ctx,f):
    f=int(f)
    if not any(a<=f<b for a,b in SUPPORTED_RANGES):raise ValueError('Outside source hand and boots inserts')
    front=f<19033;H.set_visible(ctx['front'],front);H.set_visible(ctx['moving'],front);H.set_visible(ctx['top'],not front)
    if front:
        u=ease((f-18998)/18);ctx['front'].location.z=26/160*u
        set_morph(ctx['hand_outline'],u,-1.3);set_morph(ctx['hand'],u);set_morph(ctx['shade'],u)
        set_morph(ctx['strip_outline'],u,-1.3);set_morph(ctx['strip'],u)
        H.set_visible(ctx['hole'],u<.40);H.set_visible(ctx['creases'],u>.55)
        ctx['shadow'].location.x=160/160*u;ctx['shadow'].scale.x=1+.2*u
    else:
        u=ease((f-19057)/33);ctx['topstrip'].location=(.14*u,0,.015*u);ctx['topboots'].location=(.105*u,0,.12*u);ctx['top_shadow'].location=(.14*u,0,.15);ctx['top_shadow'].scale=(.90,1,.7)
    bpy.context.view_layer.update();return {'frame':f,'visual_approved':False,'construction':'Authored shallow Blender geometry and shape-key hand/strip motion'}
def bake(ctx,frame):bake_pose(ctx['rig'],frame)
def finalize(ctx):finalize_bake(ctx['rig'])
