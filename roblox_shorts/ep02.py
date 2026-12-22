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

    repair = shot("02_patch_wheel",4.7,yard,camera(tx=.22,ty=2.86,tz=1.36,dist=9.45,az=-26,el=24),
                  camera(tx=.60,ty=3.12,tz=.75,dist=6.1,az=-17,el=20))
    repair.cam.key(2.02, tx=.63, ty=3.18, tz=.67, dist=5.9, az=-24, el=27)
    lead = avatar(repair,"GAX",-1.35,1.65,"worried",-38)
    track(repair,False)
    mesh(repair,"GAX racer",CAR,1.62,[(0,(.55,3.14,.16))],hide_wheel="wheel-fr")
    mesh(repair,"Spare wheel",WHEEL,.463,[(0,(.11,3.88,.06)),(1.1,(.11,3.88,.06)),
          (1.61,(.64,3.83,.48)),(2.02,(.96,3.66,.18)),(2.22,(.897,3.603,.16))],
         [(0,(27,0,0)),(1.40,(42,0,0)),(2.22,(0,0,0))])
    keys(lead,[(0,{"torso.pitch":22,"head.nod":31,"rarm.swing":28,"legs.swing":-12}),
               (1.12,{"torso.pitch":34,"head.nod":36,"rarm.swing":46}),
               (2.1,{"torso.pitch":21,"rarm.swing":76,"head.turn":-24}),
               (3.42,{"rarm.swing":61,"head.nod":14}),(4.47,{"arms.swing":21,"torso.pitch":8})])
    emotion(lead,3.45,"grin")
    cue(repair,1.1,"cloth_1",.39); cue(repair,2.22,"wood_knock_0",.67)

    skid=shot("03_skid",4.9,yard,camera(tx=1.50,ty=3.15,tz=.78,dist=7.8,az=-30,el=28),
              camera(tx=.10,ty=.15,tz=.68,dist=7.2,az=-26,el=25))
    skid.cam.key(1.53, tx=1.38, ty=2.14, tz=.55, dist=7.0, az=-34, el=30)
    skid.cam.key(3.22, tx=.21, ty=.14, tz=.37, dist=6.65, az=-29, el=31)
    track(skid,False)
    lead=avatar(skid,"GAX",-1.8,2.35,"grin")
    mesh(skid,"Patched racer",CAR,1.23,[(0,(1.53,3.33,.16)),(.75,(1.53,3.33,.16)),
         (1.5,(1.55,2.1,.16)),(2.37,(1.26,.95,.16)),(2.85,(.48,.37,.19)),
         (3.25,(.19,.06,.15)),(4.7,(.19,.06,.15))],
         [(0,(0,0,182)),(1.85,(0,7,173)),(2.85,(0,-11,117)),(3.35,(0,0,137))],rolling=[.75,3.27,9])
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

    race=shot("05_beat_the_curve",6.0,yard,camera(tx=1.41,ty=2.83,tz=.62,dist=8.0,az=-24,el=37),
              camera(tx=-1.72,ty=-3.90,tz=.62,dist=8.45,az=-7,el=45))
    race.cam.key(2.65, tx=.44, ty=.41, tz=.56, dist=8.65, az=-14, el=43)
    race.cam.key(4.93, tx=-1.74, ty=-3.57, tz=.54, dist=8.15, az=-8, el=49)
    track(race)
    lead=avatar(race,"GAX",-3.02,-3.3,"worried",18)
    rival=avatar(race,"Rival",.19,-3.5,"grin",20)
    mesh(race,"GAX racer",CAR,1.17,[(0,(1.22,3.17,.15)),(.72,(1.28,2.78,.15)),(1.46,(1.13,1.78,.15)),
         (2.22,(.74,.66,.15)),(3.0,(-.41,-.36,.15)),(3.6,(-1.12,-1.34,.15)),
         (4.27,(-1.49,-2.46,.15)),(4.9,(-1.89,-3.79,.13)),(5.72,(-2.11,-4.56,.06))],
         [(0,(0,0,165)),(1.65,(0,3,155)),(2.8,(0,7,136)),(4,(0,3,158)),(5,(0,0,166))],
         rolling=[.1,5.72,13])
    mesh(race,"Rival racer",RIVAL,1.16,[(0,(2.0,3.06,.15)),(.72,(1.91,2.23,.15)),(1.46,(1.43,1.3,.15)),
         (2.23,(.74,.27,.15)),(3.05,(.11,-.72,.15)),(3.62,(-.53,-1.57,.15)),
         (4.42,(-1.05,-2.62,.15)),(5.35,(-1.34,-3.8,.12)),(5.91,(-1.39,-4.27,.07))],
         [(0,(0,0,175)),(2,(0,3,148)),(3.15,(0,8,148)),(4.45,(0,0,164))],
         rolling=[.1,5.91,11],hue=.88)
    keys(lead,[(0,{"head.nod":18,"rarm.swing":30}),(3.9,{"head.turn":-16,"torso.pitch":14}),
               (4.92,{"arms.swing":108,"root.z":.26}),(5.67,{"root.z":0,"arms.swing":61})])
    keys(rival,[(0,{"head.nod":13}),(4.2,{"head.turn":29,"torso.pitch":13}),
                (5.07,{"arms.swing":32,"torso.pitch":-8}),(5.75,{"head.nod":27})])
    emotion(lead,4.75,"joy");emotion(rival,4.73,"shock")
    graphic(race,4.95,6.0,"title","GAX VỀ ĐÍCH")
    cue(race,4.86,"ui_confirm_1",.51)
    return [start,repair,skid,rethink,race,*subscriber_ending(yard,"6.700.000","yield")]
