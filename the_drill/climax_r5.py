"""R5 targeted climax correction. Preserve the original R4 scene outside the ending.
All new visual elements are original Blender mesh geometry; no image textures.
"""
import sys,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from episode import *
import episode as _ep
base_build=_ep.build
base_evaluate=_ep.evaluate
base_actor=_ep.actor_state
base_door=_ep.door_progress
def wreck_assets():
    def broken_cone():
        poly('BrokenConeDark',[(-65,-30),(-62,33),(-14,25),(13,18),(69,0),(14,-19),(-10,-22),(-33,-36)],'#161C24',108)
        poly('BrokenConeSilver',[(-59,-25),(-56,29),(-15,21),(12,15),(64,0),(13,-16),(-12,-18),(-33,-30)],'#8997A5',109)
        poly('ConeFacet',[(-55,23),(-19,16),(12,12),(58,1),(-10,1),(-49,7)],'#D1D8DE',109.1)
        for k in range(4):
            x=-46+k*24;r=28-k*5
            line('HelixRibDark',(x-8,-r),(x+8,r),8,'#28323D',110)
            line('HelixRib',(x-7,-r),(x+9,r),4,'#C1CBD5',110.1)
        poly('CrackedRear',[(-60,-24),(-43,-18),(-54,-6),(-35,1),(-55,12),(-48,24),(-64,30)],'#303A45',111)
    cone=group_at('DetachedDamagedHead',broken_cone)
    def core():
        bevelbox('RupturedHousing',-19,-44,38,88,'#303A45',104)
        disk('BrokenBearing',0,0,35,'#18212A',105)
        disk('BearingRim',0,0,28,'#798693',105.1)
        disk('BearingInner',0,0,20,'#171E27',105.2)
        line('Rupture',(-21,16),(17,-21),7,'#151B24',106)
        line('HotEdge',(-18,17),(12,-16),2,'#BA6339',106.1)
        poly('TornEdge',[(-18,-28),(6,-21),(22,-35),(18,-45),(-14,-44)],'#8D99A6',107)
    core=group_at('ExposedBrokenHousing',core)
    parts=[]
    for j in range(9):
        def piece(j=j):
            w=18+((j*19)%41);h=11+((j*7)%24)
            poly('ShrapnelOutline',[(-w*.5,-h*.3),(-w*.38,h*.5),(w*.45,h*.3),(w*.5,-h*.5),(-w*.1,-h*.2)],'#11171E',113)
            poly('ShrapnelMetal',[(-w*.40,-h*.23),(-w*.30,h*.38),(w*.36,h*.22),(w*.40,-h*.35),(-w*.1,-h*.11)],['#65717D','#9AA6B1','#414C59'][j%3],114)
            line('FractureEdge',(-w*.29,h*.38),(w*.36,h*.22),1.7,'#BAC4CE',114.1)
        parts.append(group_at('TornPlate_'+str(j),piece))
    extra=[particle(j+20) for j in range(18)]
    for ob in [cone,core,*parts,*extra]:setvis(ob,False)
    return cone,core,parts,extra
def build(s):
    ls=base_build(s);l=ls[0]
    l['wreck']=wreck_assets()
    def cracks():
        for a,b,c in [((-30,225),(1,194),(-10,174)),((1,194),(28,177),(21,149)),((-10,174),(-34,157),(-20,121))]:
            line('CrackBlack',a,b,4.6,'#101820',84)
            line('CrackBlack',b,c,4.2,'#101820',84)
            line('CrackEdge',(a[0]+2,a[1]-1),(b[0]+2,b[1]-1),1.2,'#9AA8B4',84.1)
    l['cracks']=group_at('CrackedArmor',cracks);l['cracks'].parent=l['machine'];setvis(l['cracks'],False)
    return ls
def evaluate(s,ls,n):
    report=base_evaluate(s,ls,n)
    t=n/60;l=ls[0];machine=l['machine'];floor=l['floor']
    cone,core,parts,extra=l['wreck']
    for ob in [cone,core,*parts,*extra,l['cracks']]:setvis(ob,False)
    if t<36.7:return report
    msc=machine.scale.x;theta=machine.rotation_euler.z
    c=math.cos(theta);si=math.sin(theta);mx,my=machine.location.x,machine.location.y
    def pos(x,y):return mx+msc*(c*x-si*y),my+msc*(si*x+c*y)
    # The rail turns; the machine rocks briefly under load, before losing its head.
    shake=.033*math.sin((t-36.7)*math.tau*7)*env(t,36.7,36.85,37.2,37.6)
    machine.rotation_euler.z=theta+shake
    setvis(l['cracks'],t>=36.92)
    sep=37.18
    if t>=sep:
        setvis(l['rotor'],False)
        hx,hy=pos(120,150)
        place(core,hx,hy,msc,theta)
        # Detached drill geometry starts exactly at the former cutter centre,
        # follows a bounded ballistic-style arc, then remains as wreckage.
        u=clamp((t-sep)/1.18);e=ease(u)
        startx,starty=pos(192,150)
        endx=540;endy=floor+50
        px=startx*(1-e)+endx*e;py=starty*(1-e)+endy*e+72*math.sin(math.pi*u)
        place(cone,px,py,msc,theta*(1-e)+1.02*e)
        # Broken plates fly from the same impact zone and settle on the floor.
        for j,ob in enumerate(parts):
            launch=sep+.027*j;u=clamp((t-launch)/(.60+.07*j))
            if t<launch:continue
            e=ease(u);x0,y0=pos(105+(j%3)*25,105+15*(j%4))
            xf=300+((j*53)%285);yf=floor+13+(j%3)*9
            x=x0*(1-e)+xf*e;y=y0*(1-e)+yf*e+(46+(j%4)*14)*math.sin(math.pi*u)
            place(ob,x,y,.83,(-1 if j%2 else 1)*(j*.35+2.2*u))
        for ob in machine.children_recursive:
            if ob.name.startswith(('AmberLamp','WarningGlow')) and t>=38.25:
                ob.hide_render=True
        report[0]['damage']='head_detached' if u<1 else 'wreck_settled'
    # Additional sparks originate at visible contact, not from the character.
    if 36.92<=t<38.9:
        strength=env(t,36.92,37.03,37.75,38.9)
        sx,sy=pos(135,145)
        for j,ob in enumerate(extra):
            u=((n+j*5)%23)/23;ang=(j*.81+.3)%(math.tau)
            dx=(46+5*j)*u*math.cos(ang);dy=(20+3*j)*u*math.sin(ang)-20*u*u
            place(ob,sx+dx,sy+dy,.85*strength,ang,visible=u<.74 and strength>.03)
    return report

def corrected_door(i,t):
    v=base_door(i,t)
    # Open the visible shutter ahead of the injured actor, not through the actor.
    return v+.33*env(t,20.92,21.16,22.35,22.76) if i==3 else v
def corrected_actor(i,t,x):
    p,h,mode=base_actor(i,t,x)
    if i!=3:return p,h,mode
    g=GAITS[i]
    # Injured duck: keep the bad arm held, lower head/shoulders before the gate.
    a=env(t,20.92,21.17,22.14,22.55)
    if a>0:
        q=make_pose(g,[34,53,-74,-104,-120,128,-35,-120,-137,-45])
        p=blend_pose(g,p,q,a);h=height(p)
        mode='hurt'
    # Begin crawling before the low tunnel, rather than standing inside its roof.
    b=ramp(t,23.7,24.18)
    if b>0:
        phase=((x-35.2)*H/72)%1
        # A short weight-bearing reach followed by a recovery stroke.
        if phase<.62:
            handx=96-72*phase;handy=4.25
        else:
            u=(phase-.62)/.38
            handx=(96-72*.62)+72*.62*ease(u)
            handy=4.25+19*math.sin(math.pi*u)
        ch=40+2*math.sin(phase*math.tau)
        q=make_pose(g,[10,29,-76,-115,-154,15,-27,-135,-148,-36])
        q=set_legs(g,q,ch,[-40-13*math.sin(phase*math.tau),-70+12*math.sin(phase*math.tau)])
        q=grip(i,q,ch,handx,handy)
        p=blend_pose(g,p,q,b)
        h=(1-b)*h+b*ch
        # Preserve bone lengths and keep both feet clear of the floor.
        feet=[p[7][1].x,p[9][1].x]
        p=set_legs(g,p,h,feet)
        if b>.995:
            p=grip(i,p,h,handx,handy)
        mode='crawl'
    return p,h,mode
_ep.door_progress=corrected_door
_ep.actor_state=corrected_actor
_ep.build=build
_ep.evaluate=evaluate
if __name__=='__main__':_ep.main()

