"""GAX follows a malfunctioning cardboard robot into a dance."""
from scenes import avatar, camera, cue, emotion, graphic, keys, mesh, shot, subscriber_ending

MUSIC = dict(track="Fearless Funk", source_drop=29.38, video_drop=18.5,
             quiet=[[2.0, 3.6], [6.5, 7.9], [11.0, 12.4], [25.5, 28.2]])
BOX = "furniture-kit/cardboardBoxClosed"
OPEN = "furniture-kit/cardboardBoxOpen"


def robot(scene, x, y, action):
    for name, asset, width in (
        ("body", BOX, 1.55), ("head", BOX, 1.08), ("arm_left", OPEN, .83),
        ("arm_right", OPEN, .83), ("foot_left", BOX, .65), ("foot_right", BOX, .65)
    ):
        scene.short_props.append(dict(name=name, asset=asset, span=width, robot=[x, y, action]))


def episode():
    stage = "school_hall"
    first = shot("01_excluded", 4.2, stage, camera(tz=2.65, dist=15.0, az=-13),
                 camera(tz=2.55, dist=13.3, az=-4))
    lead = avatar(first, "GAX", -1.7, -.1, "happy")
    rival = avatar(first, "Rival", 2.2, -.2, "smug", 28)
    robot(first, -.8, -.6, "wait")
    keys(lead, [(0, {"larm.swing": 40}), (1.0, {"larm.swing": 64, "head.turn": -15}),
                (1.7, {"root.x": -2.5, "torso.pitch": -8, "rarm.swing": 28}),
                (3.7, {"root.x": -3.1, "head.nod": 19, "arms.swing": 4})])
    keys(rival, [(0, {"rarm.swing": 54}), (1.15, {"root.x": 1.7, "rarm.swing": 76, "rarm.twist": 42}),
                 (2.5, {"rarm.swing": 18, "head.nod": -11}), (3.4, {"head.turn": 24})])
    emotion(lead, 1.2, "shock"); emotion(lead, 2.25, "worried")
    graphic(first, .15, 2.0, "title", "HỌ GẠT GAX KHỎI SÂN KHẤU")
    graphic(first, .35, 3.9, "duel", "0", "670.000")
    cue(first, 1.64, "step_tile_2", .45)
    cue(first, 2.55, "ui_drop_0", .38)
    cue(first, 3.25, "step_tile_1", .49)

    drop = shot("02_arm_drop", 4.0, stage, camera(tx=-.52, tz=2.58, dist=11.7, az=-10, el=12),
                camera(tx=-.48, tz=1.28, dist=8.05, az=-4, el=20))
    drop.cam.key(.95, tx=-.52, tz=2.28, dist=10.55, az=-9, el=12)
    drop.cam.key(1.55, tx=-.68, tz=1.04, dist=7.8, az=-5, el=20)
    lead = avatar(drop, "GAX", -2.20, 0, "neutral", -38)
    robot(drop, .62, -.08, "drop")
    keys(lead, [(0, {"rarm.swing": 61, "head.turn": -26}), (.68, {"rarm.swing": 87}),
                (1.2, {"torso.pitch": -6, "arms.swing": 29, "head.nod": 8}),
                (2.28, {"torso.pitch": 24, "head.nod": 24, "rarm.swing": 24}),
                (3.7, {"torso.pitch": 17, "head.turn": -38})])
    emotion(lead, 1.11, "shock"); emotion(lead, 2.3, "worried")
    cue(drop, .66, "wood_knock_0", .48); cue(drop, 1.49, "hit_soft_light_2", .73)

    fix = shot("03_repair", 4.6, stage, camera(tx=-.65, tz=1.13, dist=8.8, az=11, el=24),
               camera(tx=-.67, tz=2.52, dist=11.2, az=-9, el=11))
    fix.cam.key(1.78, tx=-.57, tz=1.63, dist=8.1, az=3, el=18)
    lead = avatar(fix, "GAX", -2.20, 0, "worried", -54)
    robot(fix, .62, -.08, "repair")
    keys(lead, [(0, {"torso.pitch": 37, "head.nod": 20, "rarm.swing": 14, "legs.swing": -18}),
                (.72, {"torso.pitch": 43, "rarm.swing": 32, "head.nod": 18, "root.x": -1.96}),
                (1.78, {"torso.pitch": 15, "rarm.swing": 83, "head.turn": -12, "root.x": -1.86}),
                (2.55, {"rarm.swing": 26, "head.nod": -4, "legs.swing": 0, "root.x": -2.18}),
                (3.15, {"torso.roll": -11, "larm.swing": 25, "head.tilt": 9}),
                (4.15, {"torso.roll": 7, "head.nod": 4})])
    emotion(lead, 2.55, "shock"); emotion(lead, 3.3, "grin")
    cue(fix, .8, "cloth_0", .41); cue(fix, 1.78, "wood_knock_1", .62)
    cue(fix, 2.67, "cloth_3", .37)

    try_it = shot("04_find_move", 5.7, stage, camera(tx=-.12, tz=2.5, dist=10.8, az=14),
                  camera(tx=-.15, tz=2.48, dist=11.35, az=-13))
    lead = avatar(try_it, "GAX", -2.35, 0, "grin", -8)
    friend = avatar(try_it, "Friend", 3.35, -1.6, "shock", 20)
    robot(try_it, .8, -.15, "stutter")
    keys(lead, [(0, {"torso.roll": -13, "head.tilt": 8, "larm.swing": 23}),
                (.6, {"torso.roll": 10, "rarm.swing": 33, "root.z": .12}),
                (1.2, {"torso.roll": 0, "root.z": 0, "head.turn": -18}),
                (2.18, {"larm.raise": 34, "head.nod": -10, "torso.roll": -11}),
                (3.15, {"rarm.raise": 37, "larm.raise": 7, "torso.roll": 12, "root.z": .19}),
                (4.18, {"rarm.raise": 10, "larm.raise": 29, "torso.roll": -10, "root.z": 0}),
                (5.45, {"arms.swing": 38, "head.nod": 10, "torso.roll": 0})])
    keys(friend, [(0, {"head.turn": 34, "arms.swing": 21}),
                  (2.7, {"rarm.swing": 84, "head.turn": 48}),
                  (5.55, {"larm.swing": 36, "head.nod": -8})])
    emotion(friend, 2.65, "happy")
    cue(try_it, .75, "step_tile_0", .47); cue(try_it, 3.47, "step_tile_3", .48)
    cue(try_it, 4.55, "ui_pop_0", .34)

    dance = shot("05_duet", 7.0, stage, camera(tx=-.40, tz=2.64, dist=13.1, az=-10),
                 camera(tx=-.05, tz=2.80, dist=12.5, az=12))
    dance.cam.key(2.35, tx=-.62, tz=2.34, dist=10.65, az=6, el=9)
    dance.cam.key(4.0, tx=-.08, tz=2.84, dist=12.8, az=12, el=8)
    lead = avatar(dance, "GAX", -2.25, 0, "joy")
    rival = avatar(dance, "Rival", 3.8, -.65, "shock", 22)
    robot(dance, .84, -.12, "dance")
    for index in range(15):
        t = index * .455
        side = (-1) ** index
        keys(lead, [(t, {"torso.roll": 18 * side, "head.tilt": -10 * side, "root.z": .31,
                         "root.x": -2.25 + .31 * side, "root.yaw": -8 * side,
                         "rarm.swing": 43 + 19 * side, "larm.swing": 43 - 19 * side,
                         "larm.raise": 28 + 14 * side, "rarm.raise": 28 - 14 * side}),
                    (t+.23, {"root.z": .02, "head.nod": 9, "lleg.swing": side * 23, "rleg.swing": -side * 23})])
        cue(dance, t+.23, f"step_tile_{index % 5}", .36)
    keys(rival, [(0, {"head.turn": 35}), (2.2, {"torso.pitch": 9, "arms.swing": 40}),
                 (4.2, {"head.nod": -11, "rarm.swing": 57}), (6.3, {"rarm.swing": 76})])
    graphic(dance, 3.9, 6.8, "count", "120.000", "GAX")
    cue(dance, 3.91, "ui_confirm_2", .44)
    return [first, drop, fix, try_it, dance, *subscriber_ending(stage, "1.000.000")]
