"""GAX turns the pull of a patched toy wheel into a race-winning line."""
from scenes import avatar, camera, cue, emotion, graphic, keys, mesh, shot, subscriber_ending

MUSIC = dict(track="Royalty Funk", source_drop=46.48, video_drop=19.6,
             quiet=[[1.0,3.1],[7.3,9.1],[12.0,13.3],[25.0,27.5]])
CAR = "toy-car-kit/vehicle-racer-low"
RIVAL = "toy-car-kit/vehicle-speedster"
WHEEL = "toy-car-kit/wheel-small"
TRACK = "toy-car-kit/track-narrow-curve"


def piece(scene,name,asset,size,loc,angle=0):
    mesh(scene,name,asset,size,[(0,loc)],[(0,(0,0,angle))])


def track(scene, gate=True):
    piece(scene,"Curve",TRACK,7.43,(0,0,.025))
    if gate:
        piece(scene,"Finish","toy-car-kit/gate-finish",2.2,(-1.68,-3.55,.11))


def episode():
    yard = "school_front"
    start = shot("01_gate_closed",4.25,yard,camera(tx=.55,ty=2.9,tz=2.5,dist=12.4,az=-13),
                 camera(tx=.53,ty=2.55,tz=2.2,dist=10.7,az=-6))
    lead = avatar(start,"GAX",-1.05,2.4,"happy")
    rival = avatar(start,"Rival",3.1,2.5,"smug",25)
    track(start,False)
    mesh(start,"GAX racer",CAR,1.34,[(0,(.66,3.12,.16)),(2.1,(.61,3.03,.16)),
                                   (3.2,(.17,3.2,.12))],hide_wheel="wheel-fr")
    piece(start,"Rival racer",RIVAL,1.55,(1.93,2.91,.18))
    mesh(start,"Red gate","toy-car-kit/gate-finish",2.2,
         [(0,(2.27,2.55,.12)),(1.28,(2.27,2.55,.12)),(2.14,(1.02,2.55,.12))])
    keys(lead,[(0,{"rarm.swing":48,"head.nod":10}),(1.32,{"head.turn":-37,"head.nod":-3}),
               (2.18,{"torso.pitch":-11,"arms.swing":32}), (3.4,{"head.nod":26,"arms.swing":7})])
    keys(rival,[(0,{"rarm.swing":60}),(2.14,{"rarm.swing":92,"torso.pitch":12}),
                (3.0,{"rarm.swing":13,"head.nod":-10})])
    emotion(lead,1.95,"shock"); emotion(lead,2.82,"worried")
    graphic(start,.1,2.1,"title","XE CỦA GAX BỊ CHẶN Ở VẠCH")
    graphic(start,.25,3.9,"duel","0","980.000")
    cue(start,2.12,"wood_knock_1",.55)
    cue(start,3.2,"hit_soft_light_2",.48)

    repair = shot("02_patch_wheel",4.7,yard,camera(tx=-.15,ty=2.6,tz=1.1,dist=8.3,az=20,el=16),
                  camera(tx=.22,ty=2.8,tz=.91,dist=7.2,az=13,el=20))
    lead = avatar(repair,"GAX",-1.4,1.9,"worried",-27)
    track(repair,False)
    mesh(repair,"GAX racer",CAR,1.62,[(0,(.46,3.14,.22)),(1.0,(.46,3.14,.22)),
          (2.65,(.62,3.14,.24)),(4.1,(.61,3.10,.16))],
         [(0,(0,0,-5)),(2.65,(0,11,0)),(4.1,(0,0,4))],hide_wheel="wheel-fr")
    mesh(repair,"Spare wheel",WHEEL,.43,[(0,(.08,2.55,.03)),(1.28,(.08,2.55,.03)),
          (2.02,(.95,3.12,.35)),(3.37,(1.03,2.67,.15)),(4.6,(1.03,2.67,.15))],
         [(0,(0,0,0)),(1.4,(56,0,0)),(3.37,(0,0,4))])
    keys(lead,[(0,{"torso.pitch":22,"head.nod":31,"rarm.swing":28,"legs.swing":-12}),
               (1.12,{"torso.pitch":34,"head.nod":36,"rarm.swing":46}),
               (2.1,{"torso.pitch":21,"rarm.swing":76,"head.turn":-24}),
               (3.42,{"rarm.swing":61,"head.nod":14}),(4.47,{"arms.swing":21,"torso.pitch":8})])
    emotion(lead,3.45,"grin")
    cue(repair,1.1,"cloth_1",.39); cue(repair,2.02,"hit_soft_light_2",.56)
    cue(repair,3.37,"wood_knock_0",.68)

    skid=shot("03_skid",4.9,yard,camera(tx=1.38,ty=2.28,tz=.8,dist=7.8,az=30,el=19),
              camera(tx=.04,ty=.68,tz=1.3,dist=7.1,az=39,el=22))
    track(skid,False)
    lead=avatar(skid,"GAX",-1.8,2.35,"grin")
    mesh(skid,"Patched racer",CAR,1.23,[(0,(1.53,3.33,.16)),(.75,(1.53,3.33,.16)),
         (1.5,(1.55,2.1,.16)),(2.37,(1.26,.95,.16)),(2.85,(.48,.37,.19)),
         (3.25,(.19,.06,.15)),(4.7,(.19,.06,.15))],
         [(0,(0,0,2)),(1.85,(0,7,-7)),(2.85,(0,-8,-42)),(3.35,(0,0,-34))],rolling=[.75,3.27,9])
    keys(lead,[(0,{"head.nod":16,"rarm.swing":79}),(1.05,{"head.turn":-25,"rarm.swing":27}),
               (2.9,{"torso.pitch":-6,"head.nod":12,"arms.swing":37}),
               (4.2,{"head.nod":20,"arms.swing":12})])
    emotion(lead,2.71,"shock");emotion(lead,3.47,"worried")
    cue(skid,.76,"wood_knock_3",.55);cue(skid,2.86,"wood_knock_2",.67)
    cue(skid,3.28,"hit_soft_light_3",.51)

    rethink=shot("04_change_angle",5.75,yard,camera(tx=1.31,ty=2.67,tz=2.2,dist=8.85,az=-11,el=13),
                 camera(tx=.87,ty=2.38,tz=2.0,dist=8.15,az=3,el=17))
    track(rethink,False)
    lead=avatar(rethink,"GAX",-.72,2.3,"worried",-25)
    rival=avatar(rethink,"Rival",3.47,2.07,"smug",20)
    mesh(rethink,"GAX angled racer",CAR,1.33,[(0,(1.7,3.29,.16)),(2.5,(1.7,3.29,.16)),
          (3.91,(1.23,3.27,.16)),(5.7,(1.21,3.19,.16))],
         [(0,(0,0,5)),(3,(0,0,5)),(4.2,(0,0,-26))])
    piece(rethink,"Rival racer",RIVAL,1.38,(2.03,3.15,.17))
    keys(lead,[(0,{"head.nod":26,"torso.pitch":16,"rarm.swing":29}),
               (1,{"head.turn":-34,"head.nod":12}),(2.3,{"torso.pitch":-8,"head.nod":-5}),
               (3.6,{"head.turn":-12,"rarm.swing":82,"torso.pitch":21}),
               (5.2,{"rarm.swing":94,"head.nod":17})])
    keys(rival,[(0,{"rarm.swing":76}),(3.25,{"head.nod":-10,"torso.roll":7}),
                (5.35,{"rarm.swing":88,"head.nod":21})])
    emotion(lead,2.31,"grin")
    cue(rethink,3.93,"cloth_2",.36);cue(rethink,5.57,"wood_knock_0",.41)

    race=shot("05_beat_the_curve",6.0,yard,camera(tx=1.3,ty=2.5,tz=.94,dist=8.9,az=22,el=29),
              camera(tx=-1.51,ty=-3.12,tz=.95,dist=6.9,az=-37,el=10))
    track(race)
    lead=avatar(race,"GAX",-3.02,-3.3,"worried",18)
    rival=avatar(race,"Rival",.19,-3.5,"grin",20)
    mesh(race,"GAX racer",CAR,1.17,[(0,(1.22,3.17,.15)),(.72,(1.28,2.78,.15)),(1.46,(1.13,1.78,.15)),
         (2.22,(.74,.66,.15)),(3.0,(-.41,-.36,.15)),(3.6,(-1.12,-1.34,.15)),
         (4.27,(-1.49,-2.46,.15)),(4.9,(-1.89,-3.79,.13)),(5.72,(-2.11,-4.56,.06))],
         [(0,(0,0,-15)),(1.65,(0,3,-25)),(2.8,(0,7,-44)),(4,(0,3,-22)),(5,(0,0,-14))],
         rolling=[.1,5.72,13])
    mesh(race,"Rival racer",RIVAL,1.16,[(0,(2.0,3.06,.15)),(.72,(1.91,2.23,.15)),(1.46,(1.43,1.3,.15)),
         (2.23,(.74,.27,.15)),(3.05,(.11,-.72,.15)),(3.62,(-.53,-1.57,.15)),
         (4.42,(-1.05,-2.62,.15)),(5.35,(-1.34,-3.8,.12)),(5.91,(-1.39,-4.27,.07))],
         [(0,(0,0,-5)),(2,(0,3,-32)),(3.15,(0,8,-32)),(4.45,(0,0,-16))],rolling=[.1,5.91,11])
    keys(lead,[(0,{"head.nod":18,"rarm.swing":30}),(3.9,{"head.turn":-16,"torso.pitch":14}),
               (4.92,{"arms.swing":108,"root.z":.26}),(5.67,{"root.z":0,"arms.swing":61})])
    keys(rival,[(0,{"head.nod":13}),(4.2,{"head.turn":29,"torso.pitch":13}),
                (5.07,{"arms.swing":32,"torso.pitch":-8}),(5.75,{"head.nod":27})])
    emotion(lead,4.75,"joy");emotion(rival,4.73,"shock")
    graphic(race,4.95,6.0,"title","GAX VỀ ĐÍCH")
    cue(race,4.86,"ui_confirm_1",.51)
    return [start,repair,skid,rethink,race,*subscriber_ending(yard,"6.700.000","yield")]
