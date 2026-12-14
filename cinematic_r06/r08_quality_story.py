"""R08 independent integrated story. Authored shot/pose/event data owns
camera, acting, captions and visual cues. Reuse native planar shell and rig.
No source-pixel production input. All rocket losses are symbolic montage art.
"""
from planar import *
import full_story as base
import director as d
import story as legacy
import native_fx as fx
from r08_direction import shot_at,camera_intent,fit_camera,caption_for,pose_at,SHOTS
from r08_actor import draw_pose,solve_pose,neutral
from r08_art import ArtPicture,stage,finish,trail,exhaust,explosion
from r08_repairs import repair_scene
from r08_console import control_room
from functools import lru_cache
from r08_hero_quality_delta import wet_floor_attenuation,hero_core,hero_ground_billows,hero_column
from r08_continuity_delta import payoff_layout,contact_accent
from r08_orbit_quality_delta import paint_orbit_earth
from r08_loss_quality_delta import loss_art,panel_art
from r08_trail_quality_delta import corrected_trail
trail=corrected_trail
G=842
TIMELINE=[(s["id"],s["start"],s["end"]) for s in SHOTS]
make=base.make_state
def midpoint(a,b):return xy(a,b,.5)
def bounds(state):
    h={"full":442.,"lower":306.,"upper":136.}[state.get("part","full")]
    return [transform((u,v),*state["nozzle"],state["scale"],state["angle"]) for u in (-23,23) for v in (-h,0)]
def actor_bounds(p,scale):
    return [(p["head"][0]+u*13*scale,p["head"][1]+v*13*scale) for u in (-1,1) for v in (-1,1)]+[(a[0],a[1]+5*scale) for a in p["feet"]]
def camera(f,anchors,pts=(),margin=(28,90,28,58)):
    return View(*fit_camera(camera_intent(f,anchors),pts,margin))
def cue(pic,glyph,label,detail="",alpha=1.,size=23):
    if alpha<=.001:return
    b=pic.batch("Editorial / R08 state-confirmed minimal cue",111)
    pic.text(b,glyph,label,(360,78),size,WHITE,track=1.75,maxwidth=610,alpha=alpha)
    if detail:pic.text(b,glyph,detail,(360,111),12,(174,183,198),track=1.3,maxwidth=570,alpha=alpha)
def phase(f,a,b):return smooth((f-a)/max(1,b-a))
def first_pose(f):
    if f<118:
        w=phase(f,77,86)*(1-phase(f,90,104))
        return dict(base=447,ground=881,scale=1.4,face=-1,track="setup",contacts={1:((383,779),w)})
    return dict(base=433,ground=881,scale=1.4,face=-1,track="flight1")
def first_scene(f,glyph,draw):
    state=d.failure_state(max(118,f));last=d.failure_state(d.T-1)
    if f<118:state=dict(d.failure_state(118),thrust=0.)
    args=first_pose(f);p=solve_pose(f,**args)
    impact=d.IMPACT;target=state["center"] if state else last["center"]
    anchors={"CONTROL_GROUP":(407,776),"PAD_GROUP":(360,568),
             "ROCKET_CENTER":target,"IMPACT_CREW_GROUP":midpoint(impact,p["head"]),
             "MUSK":p["head"]}
    pts=actor_bounds(p,1.4) if f<100 else bounds(state) if state else []
    if 270<=f<327:
        pts+=actor_bounds(p,1.4)+[(impact[0]-78,impact[1]-56),(impact[0]+94,impact[1]+61)]
    if f>=100 and f<145:
        pts+=actor_bounds(p,1.4)
    v=camera(f,anchors,pts)
    age=(f-d.T)/30
    if 0<=age<.23:
        q=math.exp(-age*16)
        v.x+=3.0*q*sin(age*65);v.y+=2.2*q*sin(age*79)
    pic=ArtPicture(v)
    if draw:
        stage(pic,f,False,fx.burst_light(age) if f>=d.T else 0.)
        # Retain actual cabinet and its switch, on the same projection as Musk.
        base.first_controller(pic,f)
        if f>=118:
            trail(pic,f,base.first_trail_state,118,False,loss_frame=d.T)
            fx.ground_cloud(pic,f,118,255,G,False)
        if state:
            if f>=118:exhaust(pic,state,f)
            base.airframe(pic,glyph,state,1,layer=63)
        if f>=d.T:
            loss_art(pic,f,d.T,impact)
            panel_art(pic,f,d.T,last,impact)
    # Both actor and its support floor are part of the same shared world.
    a=draw_pose(pic,"Elon / R08 first launch and rear-blast reaction",f,**args,
                rim=fx.burst_light(age),draw=draw)
    other=draw_pose(pic,"Technical crew / delayed observation",f,563,G,1.,-1,
                    frame_offset=5,draw=draw,rim=.5*fx.burst_light(age))
    if draw:
        if f>=d.T:fx.light_receivers(pic,impact,fx.burst_light(age))
        if f<64:cue(pic,glyph,"THREE FAILURES. ONE BREAKTHROUGH.","2006 - 2008",1-phase(f,42,64),size=21)
        elif 108<=f<159:cue(pic,glyph,"FLIGHT 01","MARCH 2006",1-phase(f,138,159))
        if f>=313:
            label=caption_for("VISIBLE_LOSS_01",f,{"SYMBOLIC_BLAST_VISIBLE":state is None and last is not None})
            if label:cue(pic,glyph,label,"",phase(f,313,318))
    pic.audit["event"]={"scene":shot_at(f)["id"],"rocket":state,"impact":impact,"loss_visible":f>=294 and state is None,
                        "foreground_height_fraction":(max(t[1] for t in a["feet"])-a["head"][1]+13*1.4)*v.zoom/1280}
    return finish(pic)
@lru_cache(maxsize=500)
def secondary(f,n):
    """Symbolic flight states; actual drawn parts share a seam and are
    driven by the event table, rather than by an independent title timer."""
    start,split,end=(365,435,530) if n==2 else (561,665,745)
    if not start<=f<end:return ()
    u=clamp((f-start)/(split-start))
    x=392+22*u*u;y=G-18-(422 if n==2 else 501)*(.20*u+.80*u*u)
    ang=.055*u;sc=1.
    if f<split:
        return (make(x,y,ang,sc,phase(f,start,start+5),"full",y>G-145),)
    k=f-split
    # At split the lower top and upper base are the same world anchor.
    if n==2:
        t=k/95
        lower=make(x-91*t,y+165*t*t,ang-.36*phase(k,0,74),sc,0.,"lower")
        j=transform((0,-306),x,y,sc,ang)
        q=k/95
        uy=j[1]-167*(.80*q+.20*ease(q));ux=j[0]+122*q*q
        thrust=(1-phase(f,465,486))*phase(f,437,445)
        upper=make(ux,uy,ang+.35*phase(f,486,530),sc,thrust,"upper")
        return (lower,upper)
    # Open the visual stage gap, then close it exactly for the authored
    # recontact cue. This is art timing, not a physical simulation.
    q=phase(f,665,745);after=phase(f,689,745)
    lower=make(x-19*q,y-38*phase(f,665,689)+90*after,ang-.26*after,sc,0.,"lower")
    joint=transform((0,-306),*lower["nozzle"],sc,lower["angle"])
    if f<=689:
        gap=36*sin(pi*clamp((f-665)/24))
        ux,uy=transform((0,-gap),*joint,1.,lower["angle"])
        upper=make(ux,uy,lower["angle"],sc,0.,"upper")
    else:
        upper=make(joint[0]+106*after,joint[1]-28*after,lower["angle"]+.64*after,sc,0.,"upper")
    return lower,upper
def active_exhaust(f,n):
    st=secondary(f,n)
    return max(st,key=lambda x:x["thrust"]) if st else None
def stage_gap(states):
    if len(states)!=2:return 0.
    lower,upper=states
    j=transform((0,-306),*lower["nozzle"],lower["scale"],lower["angle"])
    return dist(j,upper["nozzle"])
def secondary_scene(f,glyph,n,draw):
    st=secondary(f,n);assert st
    full=st[0];upper=st[-1];join=transform((0,-306),*full["nozzle"],full["scale"],full["angle"])
    anchors={"PAD_GROUP":(360,568),"ROCKET_CENTER":full["center"],
             "STAGES_GROUP":midpoint(full["center"],upper["center"]),"UPPER_STAGE":upper["center"],"STAGE_JOINT":join}
    # After flight 2's split, camera deliberately favors the upper stage.
    focus=st if n==3 or f<455 else (upper,)
    pic=ArtPicture(camera(f,anchors,[p for s in focus for p in bounds(s)]))
    start=365 if n==2 else 561
    old=secondary(486,n) if n==2 else secondary(689,n)
    failed2=n==2 and len(st)==2 and f>=486 and st[-1]["thrust"]<=.001 and secondary(474,2)[-1]["thrust"]>.01
    failed3=n==3 and f>=689 and stage_gap(secondary(677,3))>20 and stage_gap(old)<.001
    event="VISIBLE_ENGINE_CUT_02" if n==2 else "VISIBLE_RECONTACT_03"
    confirmed={"UPPER_ENGINE_OFF_AFTER_VISIBLE_FADE_AND_COAST":failed2,"VISIBLE_STAGE_GAP_THEN_RECONTACT":failed3}
    if draw:
        stage(pic,f,False,.14*(1-phase(f,start,start+35)))
        trail(pic,f,lambda k:active_exhaust(k,n),start,False,loss_frame=486 if n==2 else 689)
        fx.ground_cloud(pic,f,start,392,G,False)
        for s in st:
            base.airframe(pic,glyph,s,n,s["part"],mirror=s["nozzle"][1]>G-146)
            exhaust(pic,s,f,False)
        if n==3 and failed3 and f<705:
            a=(1-phase(f,691,705))
            fx.soft_glow(pic,"R08 stage joint / brief symbolic interaction cue",68,*st[1]["nozzle"],47,37,(255,191,100),a*.72)
        label=caption_for(event,f,confirmed)
        if label:
            cue(pic,glyph,label,"ORBIT NOT REACHED" if n==2 else "STAGE SEPARATION",phase(f,486 if n==2 else 689,492 if n==2 else 695))
        elif f<start+43:cue(pic,glyph,"FLIGHT "+str(n).zfill(2),"MARCH 2007" if n==2 else "AUGUST 2008",1-phase(f,start+23,start+43))
    draw_pose(pic,"Elon / distinct flight observation",f,249,G+20,1.16,1,draw=draw)
    draw_pose(pic,"Technical crew / delayed observation",f,572,G+7,1.03,-1,frame_offset=5,draw=draw)
    pic.audit["event"]={"scene":"FLIGHT0"+str(n),"rocket_parts":st,"confirmed":confirmed,"stage_gap":stage_gap(st),"failed_caption":caption_for(event,f,confirmed)}
    return finish(pic)
def hero_scene(f,glyph,draw):
    state=d.hero_state(f);lift=G-18-state["nozzle"][1]
    # Authored framing, with the bounds fit only as guardrail. Pad stays
    # readable for liftoff, then the camera intentionally follows skyward.
    col=midpoint(state["tip"],(392,G))
    anchors={"HERO_PAD_GROUP":(382,506),"HERO_COLUMN":col,"ROCKET_CENTER":state["center"]}
    pts=bounds(state)
    if f<936:pts+=[(185,G),(597,G)]
    pic=ArtPicture(camera(f,anchors,pts,margin=(26,60,26,42)))
    power=.86*state["thrust"]*max(.06,1-lift/620)
    if draw:
        def upper_sky():
            l,t,r,b=pic.view.bounds;bg=pic.batch("R08 / upper atmosphere",0)
            bg.quad(l-10,t-10,r-l+20,b-t+20,(4,7,17),(14,21,39))
            rng=random.Random(93)
            for i in range(110):
                x=rng.uniform(-550,1800);y=rng.uniform(-5500,1000)
                if l<x<r and t<y<b:bg.circle(x,y,.8,.8,(145,165,191),.37,n=8)
        def attenuate(groups,keep):
            for g in groups:
                if isinstance(g,Batch):
                    g.c=[(c[0],c[1],c[2],c[3]*keep) for c in g.c]
                    g.material=[int(min(g.c[j][3] for j in face)<.999) for face in g.faces]
                elif isinstance(g,fx.Puffs):
                    g.cards=[(x,y,rx,ry,c,a*keep,seed,ang) for x,y,rx,ry,c,a,seed,ang in g.cards]
                else:raise TypeError("Unexpected hero background group: "+type(g).__name__)
        # Crossfade only the background, never the hero or plume.
        # This removes the actual one-frame environment discontinuity at 1039.
        if 1034<f<1062:
            upper_sky()
            begin=len(pic.groups)
            stage(pic,f,True,power)
            attenuate(pic.groups[begin:],1-phase(f,1034,1062))
        elif pic.view.bounds[3]>G-425:
            stage(pic,f,True,power)
        else:
            upper_sky()
        bottom=pic.view.bounds[3]
        if f<=1034:
            if bottom>G-260:hero_ground_billows(pic,f,d.LAUNCH,392,G)
        elif bottom>G-510:
            # Retain elevated cloud cards through their natural camera exit.
            begin=len(pic.groups)
            hero_ground_billows(pic,f,d.LAUNCH,392,G)
            attenuate(pic.groups[begin:],smooth((bottom-(G-510))/250))
        # Only the last launch uses the connected art-directed white column.
        # Retain the exact timeline, authored camera, airframe and actor rig.
        hero_column(pic,f,d.hero_state,d.LAUNCH,G)
        hero_core(pic,state,f,G)
        base.airframe(pic,glyph,state,4,mirror=pic.view.bounds[3]>G and lift<137)
        if f<871:cue(pic,glyph,"FLIGHT 04","28 SEPTEMBER 2008",1-phase(f,857,871))
    # A shot-table boundary is not a visibility boundary. Continue the
    # settled look-up pose after F1020 while the pad remains in view, then
    # let the camera carry the crew naturally off screen. The conservative
    # bound is above the entire world-space head/limb extent of both actors.
    # Evaluating the final ascent pose also preserves planted foot tracks.
    if f<1021 or pic.view.bounds[3]>G-180:
        crew_frame=min(f,1020)
        draw_pose(pic,"Elon / hero clearance and look-up",crew_frame,248,G+23,1.16,1,track="hero",draw=draw)
        draw_pose(pic,"Technical crew / hero delayed motion",crew_frame,575,G+12,1.02,-1,frame_offset=4,draw=draw)
    if draw:fx.light_receivers(pic,(392,G-12),power)
    pic.audit["event"]={"scene":shot_at(f)["id"],"rocket":state,"hero_projected_height":442*state["scale"]*pic.view.zoom,
                        "ignition_frame":882}
    return finish(pic)
@lru_cache(maxsize=250)
def success_stages(f):
    sc=.98;ang=.045;root=(339,733)
    if f<1137:
        q=phase(f,1115,1137)
        return (make(root[0]+8*q,root[1]-43*q,ang,sc,0.,"full"),)
    q=phase(f,1137,1155);a=phase(f,1155,1275);z=phase(f,1185,1335)
    lower=make(347-166*a,690+160*a,.045-.52*a,sc,0.,"lower")
    j=transform((0,-306),347,690,sc,ang)
    # Distinct short opening, drift, then upper-stage acceleration.
    upper=make(j[0]+9*q+205*z*z,j[1]-45*q-241*z*z,ang+.26*z,sc,phase(f,1184,1191),"upper")
    return lower,upper
def earth_art(pic,f,glyph):
    # Retain authored planar Earth from the verified R07 asset, not the
    # obsolete static dotted orbit line, title or rocket artwork.
    l,t,r,b=pic.view.bounds
    bg=pic.batch("R08 / dark deep space",0);bg.quad(l-10,t-10,r-l+20,b-t+20,(3,6,14),(12,20,37))
    rng=random.Random(19)
    for i in range(180):
        x=rng.uniform(-600,1500);y=rng.uniform(-650,1350)
        if l<x<r and t<y<b:bg.circle(x,y,rng.uniform(.45,1.1),rng.uniform(.45,1.1),(156,178,208),rng.uniform(.22,.66),n=10)
    paint_orbit_earth(pic)
def space_scene(f,glyph,draw):
    if f<1336:
        st=success_stages(f);lower=st[0];up=st[-1]
        joint=transform((0,-306),*lower["nozzle"],lower["scale"],lower["angle"])
        anchors={"STAGES_GROUP":midpoint(lower["center"],up["center"]),"STAGE_JOINT":joint,"UPPER_STAGE":up["center"]}
        pts=[p for s in (st if f<1185 else (up,)) for p in bounds(s)]
        pic=ArtPicture(camera(f,anchors,pts))
        gap=stage_gap(st)
        confirmed={"VISIBLE_STAGE_GAP":len(st)==2 and gap>15}
        label=caption_for("SEPARATED_04",f,confirmed)
        if draw:
            earth_art(pic,f,glyph)
            for s in st:
                base.airframe(pic,glyph,s,4,s["part"],False)
                exhaust(pic,s,f,False)
            if label and f<1200:cue(pic,glyph,label,"",1-phase(f,1180,1200))
        pic.audit["event"]={"scene":"SEPARATION","rocket_parts":st,"stage_gap":gap,"separated":confirmed["VISIBLE_STAGE_GAP"]}
    else:
        # Readable close upper-stage proof, then widen around a painted limb.
        q=clamp((f-1336)/221);x=115+510*(.16*q+.84*ease(q))
        rr=1410.;cx=360.;cy=1965.
        y=cy-sqrt(max(1,rr*rr-(x-cx)**2));ang=pi/2+math.atan2(x-cx,sqrt(max(1,rr*rr-(x-cx)**2)))
        state=make(x,y,ang,1.16,0.,"upper")
        anchors={"UPPER_STAGE":state["center"],"ORBIT_GROUP":(360,704)}
        pic=ArtPicture(camera(f,anchors,bounds(state)))
        if draw:
            earth_art(pic,f,glyph);base.airframe(pic,glyph,state,4,"upper",False)
            label=caption_for("ORBIT_VISIBLE",f,{"UPPER_STAGE_FOLLOWS_ORBITAL_ARC":abs(dist(state["nozzle"],(cx,cy))-rr)<.01 and q>.30})
            if label:cue(pic,glyph,label,"28 SEPTEMBER 2008",phase(f,1430,1440))
        pic.audit["event"]={"scene":"ORBIT","rocket":state,"orbit_radius_error":abs(dist(state["nozzle"],(cx,cy))-rr)}
    return finish(pic)
def payoff(f,glyph,draw):
    args1,args2,a,b,meet,w=payoff_layout(f)
    group=midpoint(a["head"],b["head"])
    anchors={"SUCCESS_GROUP":(390,G-115),"CREW_GROUP":group,"PAD_GROUP":(360,568)}
    pic=ArtPicture(camera(f,anchors,actor_bounds(a,1.3)+actor_bounds(b,1.3)))
    if draw:
        stage(pic,f,False,.08)
        cab=pic.batch("R08 / visible success status",68)
        cab.quad(382,G-119,32,112,(79,92,108),(30,40,52))
        cab.quad(387,G-113,22,24,(13,22,28))
        cab.circle(398,G-101,4,4,(112,221,157) if f>=1574 else (194,151,69),n=26)
    p1=draw_pose(pic,"Elon / directed success approach and contact",f,**args1,contacts={1:(meet,w)},draw=draw)
    p2=draw_pose(pic,"Engineer / reciprocal high-five",f,**args2,contacts={1:(meet,w)},draw=draw)
    gap=dist(p1["arms"][1][1],p2["arms"][1][1])
    if draw:
        contact_accent(pic,f,meet)
        if 1574<=f<1600:cue(pic,glyph,"ORBIT ACHIEVED","",phase(f,1574,1580)*(1-phase(f,1590,1600)))
        if 1643<=f<1668:
            sx,sy=pic.view.screen(p1["head"]);b=pic.batch("Speech / success cue",110)
            pic.text(b,glyph,"WE DID IT!",(clamp(sx,110,610),max(170,sy-44)),23.33,(215,212,210),"DID IT!",2,220,1-phase(f,1660,1668),phase(f,1643,1648))
        if f>=1701:cue(pic,glyph,"ONE MORE TRY","CHANGED EVERYTHING",phase(f,1701,1717))
        if f>=1770:
            l,t,r,bt=pic.view.bounds;bb=pic.batch("Editorial fade",120)
            bb.quad(l,t,r-l,bt-t,(0,0,0),alpha=phase(f,1770,1799))
    pic.audit["high_five_gap"]=gap
    pic.audit["event"]={"scene":"PAYOFF","success_signal":f>=1574,"hand_contact_weight":w,"palm_gap":gap}
    return finish(pic)
def raw_picture(f,glyph,draw=True):
    assert 0<=f<1800
    if f<327:return first_scene(f,glyph,draw)
    if f<365:return repair_scene(f,glyph,1,draw)
    if f<530:return secondary_scene(f,glyph,2,draw)
    if f<561:return repair_scene(f,glyph,2,draw)
    if f<745:return secondary_scene(f,glyph,3,draw)
    if f<782:return repair_scene(f,glyph,3,draw)
    if f<841:return control_room(f,glyph,draw)
    if f<1115:return hero_scene(f,glyph,draw)
    if f<1558:return space_scene(f,glyph,draw)
    return payoff(f,glyph,draw)
def picture(f,glyph,draw=True):
    pic=raw_picture(f,glyph,draw)
    if not draw:return pic
    if 327<=f<365:
        # Keep the same aged blast artwork visible across the motivated
        # close-up cut. No new flash, no scene reset.
        pic.groups=[g for g in pic.groups if not g.name.startswith("Repair / lingering rear haze")]
        loss_art(pic,f,d.T,d.IMPACT)
        panel_art(pic,f,d.T,d.failure_state(d.T-1),d.IMPACT)
        for g in pic.groups:
            if isinstance(g,fx.Puffs) and "partial near-ground smoke" in g.name:
                g.cards=[(x,y,rx,ry,col,a*.44,seed,ang) for x,y,rx,ry,col,a,seed,ang in g.cards]
    if f<1115 or f>=1558:
        state=pic.audit["event"].get("rocket")
        wet_floor_attenuation(pic,state)
    return pic
def cull(pic):return base.cull(pic)
