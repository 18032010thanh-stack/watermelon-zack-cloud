"""Additional callbacks, applied only to the isolated checkout on an Actions runner."""
import math,bpy
from math import pi,cos,sin
from mathutils import Vector
import r01_sets as R
from full_sets import build as base_build,style_actor,setup_props as base_props,update as base_update
B=R.box;D=R.cyl;T=R.torus;E=R.empty;M=R.material
H={}
def build(name,scene,look,data):
 result=base_build(name,scene,look,data)
 q=data['r01']['rewind'];J=R.STATE['set_handles']
 for ob in J.get('paper_boats',[]):R.hide_tree(ob,True)
 if 'corridor_desk' in J:R.hide_tree(J['corridor_desk'],True)
 if q['look']=='dusk':
    for o in scene.objects:
        if o.type=='LIGHT' and o.data.type=='SUN':o.data.color=(1,.67,.38)
 if q['stage']=='market':R.glb_asset('table_creativetrio.glb',(13.3,0,.1),3.05)
 return result
def dial(parent):
 root=E('chronometer',(0,.52,-.51),parent);root.rotation_euler.x=-pi/2
 for i in [-1,1]:
    B('leather_band',(0,0,-.02 if i==1 else -1.04),(1.05,.46,.054),brown,.02,root)
    B('side_band',(i*.511,0,-.53),(.058,.46,1.06),brown,.02,root)
 D('brass_housing',(0,0,0),.48,.15,gold,root,vertices=64)
 D('midnight_enamel',(0,0,.085),.441,.03,navy,root,vertices=64)
 T('bezel',(0,0,.115),.441,.034,gold,root,(0,0,0))
 pieces=[];lamps=[]
 for i in range(12):
    a=i*pi/6;B('index',(.367*sin(a),.367*cos(a),.113),(.021,.075 if i%3==0 else .04,.012),gold,.004,root,(0,0,-30*i))
    lamps.append(D('reserve',(.302*sin(a),.302*cos(a),.117),.018,.009,blue,root,vertices=12))
    p=E('cracked_glass',parent=root);pieces.append(p)
    R.curve('fracture',[(r*sin(a+b),r*cos(a+b),.163) for r,b in [(.43,0),(.32,-.12),(.29,.06),(.14 if i%2 else .24,.16)]],.005,white,p)
    R.mesh('sliver',[(.16*sin(a),.16*cos(a),.16),(.425*sin(a),.425*cos(a),.16),(.418*sin(a+.024),.418*cos(a+.024),.16)],[(0,1,2)],white,parent=p)
 needle=E('seconds',parent=root);B('luminous_hand',(0,.147,.147),(.024,.33,.018),red,.006,needle)
 B('short_hand',(-.09,.06,.128),(.037,.24,.014),gold,.007,root,(0,0,56))
 D('jewel',(0,0,.162),.043,.025,gold,root)
 knob=D('crown',(.507,0,0),.082,.15,red,root,(0,90,0))
 H['trails']=[]
 for i in range(5):
    trail=R.curve('rewind_arc',[(.495*cos(a*.084),.495*sin(a*.084),.137) for a in range(9)],.012,blue,root)
    H['trails'].append(trail)
 H.update(needle=needle,lamps=lamps,pieces=pieces,knob=knob,dial=root)
def case(q):
 root=E('case',(13.3,0,3.15) if q['stage']=='market' else (12.45,.15,.11));root.rotation_euler.z=pi/2
 B('oxblood_shell',(0,0,.19),(3.85,2.35,.38),brown,.16,root)
 B('velvet',(0,0,.39),(3.62,2.16,.14),navy,.07,root)
 hinge=E('case_hinge',(0,-1.08,.43),root);H['hinge']=hinge
 B('lid',(0,1.08,.14),(3.86,2.33,.29),brown,.14,hinge)
 B('lining',(0,1.08,-.012),(3.56,2.07,.04),navy,.02,hinge)
 for s in [-1,1]:
    B('clasp',(.97*s,1.175,.32),(.23,.08,.32),gold,.025,root)
    B('hinge',(.97*s,-1.17,.39),(.42,.12,.16),gold,.03,root)
 R.curve('handle',[(-.52,1.18,.25),(-.48,1.5,.25),(0,1.58,.25),(.48,1.5,.25),(.52,1.18,.25)],.067,gold,root)
 glasses=E('spectacles',parent=root);H['glasses']=glasses
 for x in [-1.52,-.85]:
    T('glasses',(x,.46,.51),.272,.032,gold,glasses,(0,0,0))
    R.curve('temple',[(x,.73,.5),(x+.13,.05,.52),(x+.13,-.2,.57)],.018,gold,glasses)
 B('bridge',(-1.18,.46,.51),(.18,.04,.04),gold,.015,glasses)
 B('camera',(1.07,-.27,.67),(1.27,.89,.45),navy,.09,root)
 B('viewfinder',(1.12,-.74,.76),(.52,.18,.24),gold,.048,root)
 for r,z,m in [(.393,.91,gold),(.348,.97,navy),(.24,1.04,blue)]:D('lens',(1,-.21,z),r,.11,m,root)
 D('pen',(-.85,-.75,.55),.068,1.55,gold,root,(0,90,0));D('nib',(.02,-.75,.55),.068,.21,white,root,(0,90,0),r2=.004)
 T('key_bow',(.56,.72,.53),.166,.041,gold,root,(0,0,0))
 B('key_shaft',(1.17,.72,.54),(1,.084,.08),gold,.015,root)
 for x in [1.42,1.61]:B('ward',(x,.63,.55),(.084,.22,.09),gold,.01,root)
 spare=E('pocket_watch',(-.06,.12,.55),root);H['spare']=spare
 D('case_watch',(0,0,0),.44,.14,gold,spare);D('enamel',(0,0,.09),.39,.04,navy,spare)
 for a in range(12):D('pip',(.32*sin(a*pi/6),.32*cos(a*pi/6),.13),.02,.02,blue,spare)
 B('watch_hand',(0,.12,.133),(.031,.29,.02),red,.01,spare)
def setup_props(rigs,data):
 global gold,red,blue,navy,white,brown
 H.clear();base_props(rigs,data)
 lips(rigs)
 if "kid" in rigs:rigs["kid"]["root"].scale=(.79,)*3
 gold=M('brass','#e9ab4c',.24);red=M('scarlet','#ff3422',.28,.46);blue=M('time','#2decff',.24,1.65);navy=M('enamel','#0b2533',.23);white=M('frost','#cdfaff',.2,.55);brown=M('saddle','#672e1f',.55)
 q=data['r01']['rewind'];props=q['props']
 if 'watch' in props:dial(rigs['hero']['parts']['Left Arm'])
 if 'case' in props:case(q)
 if 'ball' in props:
    b=E('red_ball');H['ball']=b;R.sphere('skin',(0,0,0),(.71,)*3,M('rubber','#e52e19',.56),b,sub=4)
    for a in [0,60,120]:T('curved_seam',(0,0,0),.707,.021,white,b,(90,0,a))
    for z in [-.52,.52]:T('ring',(0,0,z),.484,.019,navy,b,(0,0,0))
 if 'water' in props:
    water=M('aqua','#44c4e1',.17,.14)
    H['pool']=R.sphere('wet_pages',(-.3,1.71,3.218),(1,1,.037),water,sub=3)
    H['drops']=[R.sphere('splash',(0,0,0),(.05,.06,.09),water,sub=2) for i in range(15)]
    for ob in R.STATE['props']['cup'].children_recursive:
        if 'tea_surface' in ob.name:ob.data.materials[0]=water;H['surface']=ob
 if 'coin' in props:
    coin=E('lucky_coin');H['coin']=coin
    D('milled',(0,0,0),.255,.076,gold,coin);T('coin_rim',(0,0,.042),.211,.012,white,coin,(0,0,0))
    B('one',(0,0,.05),(.04,.23,.025),gold,.01,coin)
 if 'cloth' in props:H['cloth']=B('folded_cloth',(.1,1.7,3.31),(1.2,.67,.105),white,.05)
 if 'tickets' in props:
    import imported_props_v7 as P
    H['cards']=[]
    for i,ma in enumerate([blue,red,gold]):
        a=P.fitted_mesh(R,'ticket_page_quaternius.glb','card', (1.12,.86,.022),rotation=(90,0,0),loc=(2.58+1.32*i,1.88,3.17))
        P.recolor(R,a,ma);cover=B('foil',(0,0,.036),(.85,.58,.026),M('foil','#bccad0',.29),.01,a)
        for j in range(i):D('prize',((j-(i-1)*.5)*.34,0,.025),.138,.021,navy,a)
        H['cards'].append((a,cover))
 if 'shards' in props:
    H['shards']=[R.mesh('fragment',[(0,0,0),(.26,.05,0),(.14,.22,.05)],[(0,1,2)],gold if i%2 else white) for i in range(10)]
def update(scene,rigs,data):
 base_update(scene,rigs,data)
 fi=scene.frame_current-1;q=data['r01']['rewind'];c=data['r01']['action_frames'][fi]['channels'];g=c['time']
 for name,socket in H["voices"].items():socket.default_value=float(data["frames"][fi].get("speaker")==name)
 def grip(name,arm='Right Arm'):return rigs[name]['parts'][arm].matrix_world@Vector((0,0,-1.03))
 def u(t,d=1):return max(0,min(1,(g-t)/d))
 if 'dial' in H:
    H['needle'].rotation_euler.z=-math.radians(c['angle']);H['knob'].location.x=.514-.063*c['press']
    broken=c['breakage']
    for i,ob in enumerate(H['trails']):
        ob.hide_render=c['rewind']<.1 or broken>0;ob.rotation_euler.z=2*pi*i/5-g*3
        ob.scale=(1+.34*c['rewind'],)*3
    for i,p in enumerate(H['pieces']):
        a=i*pi/6;R.hide_tree(p,i>=c['cracks'] and not broken)
        p.location=(broken*sin(a)*.7,broken*cos(a)*.54,-broken*broken*(3+.05*i));p.rotation_euler.y=broken*(i+1)
    for i,o in enumerate(H['lamps']):
        o.hide_render=i>=max(1,12-c['cracks']) or broken>.08;o.data.materials[0]=red if c['red']>.24 else blue
    if broken>.7:R.hide_tree(H['dial'],True)
 if 'hinge' in H:
    H['hinge'].rotation_euler.x=c['lid']*1.87
    R.hide_tree(H['spare'],61<=g<444)
    if g>=473:
        m=rigs['old']['parts']['Right Arm'].matrix_world.copy()
        H['glasses'].matrix_world=m
        H['glasses'].matrix_world.translation=grip('old')+Vector((.3,-.22,.38))-(m.to_3x3()@Vector((-1.15,.46,.51)))
 if 'ball' in H:
    ball=H['ball'];ball.location=c['ball'];ball.rotation_euler.y=ball.location.x/.71
    if g>=393:
        anchor=(grip('kid')+grip('kid','Left Arm'))/2+Vector((0,.24,.12))
        ball.location=ball.location.lerp(anchor,u(393,3))
 if 'pool' in H:
    v=c['spill'];w=v*(1-u(426,11));H['pool'].scale=(.76*w,.65*w,.037*w)
    if 'surface' in H:H['surface'].hide_render=v>.41
    for i,o in enumerate(H['drops']):
        a=i*2.4;p=max(0,min(1,(v-.12-.022*i)*2))
        o.hide_render=p<=0 or p>=1;o.location=(.59-p*(.92+.56*sin(a)),1.72+.58*p*cos(a),3.63-.39*p+.31*sin(pi*p))
 if 'cloth' in H:H['cloth'].location=(-.43+.41*sin(5*g),1.79,3.31) if g>=426 else (1.64,1.64,3.13)
 if 'coin' in H:
    ob=H['coin'];ob.location=grip('friend' if q['stage']=='hall' else 'hero','Left Arm' if q['stage']=='hall' else 'Right Arm')
    if q['stage']=='class':
        v=u(122,.62)*(1-u(127,2));ob.location=ob.location.lerp(Vector((.37,1.13,3.27)),v);ob.rotation_euler.y=v*6
    if q['stage']=='market' and g>=59:ob.location=(12.84,1.4,3.21)
    if q['stage']=='street':ob.location.z=max(.06,ob.location.z-3*u(256.8,.64)*(1-u(258.2,.17)))
    if q['stage']=='shop':ob.hide_render=g<218;R.hide_tree(ob,g<218)
 if 'cards' in H:
    for i,(card,foil) in enumerate(H['cards']):
        v=[u(199,1.4)*(1-u(209,2)),u(216,1.5)*(1-u(227,2)),u(230,1.4)][i]
        foil.scale.x=1-v;foil.location.x=v*.42;foil.hide_render=v>=.995
 if q['id']=='RC091' and fi>=209:
    # An explicit terminal cut, inside the Blender render.
    black=H.get('black')
    if black is None:
        black=B('blackout',(0,0,0),(2,2,.01),M('blackout','#000000',1),0)
        black.parent=scene.camera;black.location=(0,0,-.19);H['black']=black
        mat=black.data.materials[0];nt=mat.node_tree;node=nt.nodes.new('ShaderNodeEmission');node.inputs[1].default_value=0;nt.links.new(node.outputs[0],next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL').inputs[0])
 if 'black' in H:H['black'].hide_render=fi<209
 if 'shards' in H:
    for i,ob in enumerate(H['shards']):
        ob.location=Vector((12.26+.5*cos(i*2),.32+.47*sin(i*2),.124)).lerp(grip('old'),u(451+i*.08,.7));ob.hide_render=g>455

def lips(rigs):
 # Keep the actor's own expressions. Insert lower-face UV mask after the
 # engine has bound its original face nodes for frame-by-frame changes.
 H['voices']={}
 for name,rig in rigs.items():
    for ma in rig['parts']['Head'].data.materials:
        if not ma.use_nodes:continue
        nt=ma.node_tree;nodes=nt.nodes;link=nt.links.new
        origin=next((n for n in nodes if n.type=='TEX_IMAGE'),None)
        if not origin:continue
        uv=nodes.new('ShaderNodeTexCoord');split=nodes.new('ShaderNodeSeparateXYZ');link(uv.outputs['UV'],split.inputs[0])
        mask=nodes.new('ShaderNodeMath');mask.operation='LESS_THAN';mask.inputs[1].default_value=.355;link(split.outputs[1],mask.inputs[0])
        level=nodes.new('ShaderNodeMath');level.operation='MULTIPLY';link(mask.outputs[0],level.inputs[0]);H['voices'][name]=level.inputs[1]
        talk=nodes.new('ShaderNodeTexImage');talk.image=bpy.data.images.load(str(R.STATE['author_root']/'assets/generated/faces/talk.png'),check_existing=True);talk.extension='CLIP'
        for port in ['Color','Alpha']:
            sockets=[l.to_socket for l in origin.outputs[port].links]
            mx=nodes.new('ShaderNodeMixRGB');link(level.outputs[0],mx.inputs[0]);link(origin.outputs[port],mx.inputs[1]);link(talk.outputs[port],mx.inputs[2])
            for sock in sockets:link(mx.outputs[0],sock)
