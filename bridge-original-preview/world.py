"""Original BRIDGE world for four preview keyframes.

Authored illustration geometry, 1080 x 1920, y down. No source-video pixels,
stair geometry, sampled poses or external bitmap assets are used here.
Actors are intentionally supplied by the parent scene module.
"""
from __future__ import annotations

import math
import random

WIDTH, HEIGHT = 1080, 1920


def _rgb(s):
    if not isinstance(s, str):
        return tuple(s[:3])
    s = s.lstrip('#')
    return tuple(int(s[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


def _mix(a, b, t):
    a, b = _rgb(a), _rgb(b)
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def _p(a, b, t):
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)


def _add(a, b):
    return a[0] + b[0], a[1] + b[1]


def _beam(c, a, b, width=14, layer=400, warm=False):
    """Outlined steel beam with one fine lit edge, never a stair riser."""
    c.line([a, b], '#081c2b', width + 5, layer=layer)
    c.line([a, b], '#63777e' if warm else '#365d6a', width, layer=layer + .01)
    c.line([(a[0] - 1.2, a[1] - width * .27),
            (b[0] - 1.2, b[1] - width * .27)],
           '#c4b78d' if warm else '#8cb5bb', 1.7, layer=layer + .02, opacity=.62)


def _bolt(c, x, y, r=5, layer=470, lit=False):
    if lit:
        c.glow(x, y, r * 7, '#ffbc5d', .25, layer=layer - .5)
    c.circle(x, y, r, '#e7b770' if lit else '#9db6b7', '#102f3a', 1.4, layer=layer)
    c.line([(x - r * .35, y), (x + r * .35, y)], '#3b4542', 1, layer=layer + .01)


def _steel_plate(c, points, layer):
    """Steel face, inset dark thickness and worn amber paint; same footprint."""
    a, b, front_b, front_a = points

    def uv(u, v):
        return _p(_p(a, b, u), _p(front_a, front_b, u), v)

    # Keep the original outline exactly. The dark front strip reads as depth
    # without moving the plate, the tool contact or its attachment points.
    c.polygon(points, '#142d36', '#102732', 2, layer=layer)
    c.polygon([a, b, uv(1, .78), uv(0, .78)], '#587782',
              '#17333e', 1, layer=layer + .02)
    c.polygon([uv(.08, .06), uv(.23, .06), uv(.23, .76), uv(.08, .76)],
              '#cba05c', layer=layer + .03)
    c.line([uv(.02, .02), uv(.98, .02)], '#d6ae69', 2.2,
           layer=layer + .04)
    c.line([uv(.02, .77), uv(.98, .77)], '#9db7ba', 1.5,
           layer=layer + .05, opacity=.75)
    # Three slotted fasteners and short bright scrapes distinguish the face
    # from an unbroken brown board, including in the wider composition.
    for u in (.15, .50, .85):
        x, y = uv(u, .42)
        _bolt(c, x, y, 4.4, layer + .10)
    for u, v, length in [(.34, .24, .09), (.62, .62, .08), (.76, .20, .05)]:
        c.line([uv(u, v), uv(u + length, v)], '#b7cbcd', 1.2,
               layer=layer + .15, opacity=.58)
    c.polygon([uv(.12, .08), uv(.17, .08), uv(.155, .22), uv(.11, .18)],
              '#39545e', layer=layer + .16)


def _sky(c, dawn=False, storm=False):
    top = '#142237' if dawn else ('#071a2b' if storm else '#071725')
    bottom = '#7f948c' if dawn else '#265a68'
    c.rect(-2, -2, 1084, 1924, top, layer=0)
    # Float-valued, narrow steps plus render dithering avoid the broad visible
    # bands of the previous staircase. These are atmospheric colour fields.
    for i in range(128):
        y = i * 12
        t = (i + .5) / 128
        c.rect(-2, y, 1084, 12.2, _mix(top, bottom, t ** 1.35), layer=1)
    c.glow(680, 1010, 800, '#62b7bd' if not dawn else '#d6b687', .32, layer=8)
    if dawn:
        c.glow(874, 590, 610, '#ffbe6c', .68, layer=12)
        c.glow(874, 590, 290, '#ffe3a0', .38, layer=13)
        c.circle(874, 590, 77, '#ffd58a', layer=14, opacity=.88)
        c.circle(874, 590, 69, '#ffe3a9', layer=14.1, opacity=.85)
    else:
        c.glow(820, 450, 330, '#718fa4', .09, layer=11)
    # Cloud masses have softened edges from overlapping analytic glow fields.
    clouds = [(90, 360, 340), (360, 240, 310), (650, 320, 440),
              (1050, 410, 350), (-130, 650, 330)]
    for i, (x, y, radius) in enumerate(clouds):
        c.glow(x, y, radius, '#04101d' if not dawn else '#394a57',
               .50 if storm else .34, layer=18 + i * .1)
    if storm:
        # An off-axis fork lights the weather, not the actor silhouette.
        path = [(950, 240), (915, 345), (951, 342), (860, 485), (881, 411)]
        c.line(path, '#7be1e8', 8, layer=26, opacity=.17)
        c.line(path, '#dbffff', 1.8, layer=26.1, opacity=.72)


def _city(c, dawn=False):
    rng = random.Random(844103)
    # Three independently spaced architectural strata. Buildings are flooded
    # below their bases, so the river carries their fragmented light below.
    for band, (base, scale, fill, side) in enumerate([
        (1130, .68, '#2b5264', '#254657'),
        (1270, .91, '#173e50', '#102f40'),
        (1435, 1.10, '#102c3e', '#0a2031'),
    ]):
        layer = 56 + band * 26
        x = -100
        while x < 1180:
            width = rng.uniform(51, 134) * scale
            height = rng.uniform(170, 420) * scale
            y = base - height
            face = _mix(fill, '#b99b79', .12) if dawn else fill
            c.polygon([(x, base), (x, y + 20), (x + width * .16, y),
                       (x + width, y), (x + width, base)], face, layer=layer)
            c.polygon([(x + width * .78, y), (x + width, y),
                       (x + width, base), (x + width * .78, base)], side, layer=layer + .1)
            if rng.random() > .35:
                c.line([(x + width * .5, y), (x + width * .5, y - rng.uniform(20, 62))],
                       face, 3, layer=layer + .2)
            if band:
                columns = max(2, int(width / 19))
                rows = int(height / 33)
                for row in range(rows):
                    for col in range(columns):
                        if rng.random() < .40:
                            xx = x + 9 + col * (width - 23) / max(1, columns - 1)
                            yy = y + 35 + row * 29
                            c.rect(xx, yy, 3.8, 9, '#9fcac9' if rng.random() < .78 else '#d9a660',
                                   layer=layer + .3, opacity=.16 + band * .07)
            x += width + rng.uniform(10, 29)
    # Very wide haze is smooth and lowers distant contrast instead of blurring
    # the bridge silhouette or drawing opaque broad horizontal bands.
    c.glow(420, 1230, 760, '#6ec1c4' if not dawn else '#d3b480', .19, layer=139)


def _water(c, dawn=False, storm=False):
    top = '#224b5b' if not dawn else '#586f70'
    bottom = '#061723' if not dawn else '#143442'
    for i in range(80):
        y = 1330 + i * 7.5
        c.rect(-2, y, 1084, 7.7, _mix(top, bottom, (i + .5) / 80), layer=150)
    c.glow(750 if dawn else 500, 1480, 460, '#bba273' if dawn else '#4296a6',
           .26 if dawn else .18, layer=153)
    rng = random.Random(11284)
    # Reflections lengthen and widen towards camera. Most are broken small
    # strokes; the amber destination has a recognisable reflection path.
    for i in range(165):
        y = rng.uniform(1340, 1910)
        depth = (y - 1330) / 590
        x = rng.uniform(-50, 1130)
        w = rng.uniform(7, 40) * (.5 + depth * 1.7)
        color = '#81aeb6' if rng.random() < .82 else '#c79f65'
        c.line([(x, y), (x + w, y - rng.uniform(-1, 2))], color,
               .65 + depth * 1.2, layer=156, opacity=rng.uniform(.06, .18))
    for i in range(23):
        y = 1380 + i * 20
        center = 917 - i * 4.8 + math.sin(i * 1.7) * 13
        width = 8 + i * 2.2
        c.line([(center - width, y), (center + width, y)], '#f3bd75',
               1.1 + i * .035, layer=157, opacity=.18 if dawn else .09)
    # Broken wet reflections add material information without a bitmap.
    for center in (174, 286, 472, 715, 960):
        for i in range(9):
            y = 1410 + i * 49 + rng.uniform(-13, 13)
            width = rng.uniform(10, 34) * (1 + i * .09)
            x = center + rng.uniform(-28, 28)
            c.line([(x - width, y), (x + width, y - 2)],
                   '#cda465' if center == 960 else '#70b9bd',
                   2.1 + i * .1, layer=157.3, opacity=.21 if dawn else .15)
    if storm:
        for i in range(25):
            x, y = rng.uniform(0, 1080), rng.uniform(1410, 1840)
            c.ellipse(x, y, rng.uniform(7, 18), 2, '#6797a1',
                      layer=158, opacity=.13)


def _pylon(c, x, y, width=88, height=600, warm=False, layer=220):
    front = '#435c63' if warm else '#244b5a'
    side = '#243f4d' if warm else '#153746'
    c.polygon([(x, y), (x + width * .72, y - 24), (x + width, y),
               (x + width, y + height), (x, y + height)], front,
              '#102733', 3, layer=layer)
    c.polygon([(x + width * .72, y - 24), (x + width, y),
               (x + width, y + height), (x + width * .72, y + height - 12)], side,
              layer=layer + .1)
    c.line([(x + 10, y + 6), (x + 10, y + height - 5)],
           '#bfae82' if warm else '#75b3bc', 2.1, layer=layer + .2, opacity=.58)
    for yy in range(round(y + 100), round(y + height), 112):
        c.line([(x + 3, yy), (x + width * .70, yy - 16)], '#0d2b39', 2,
               layer=layer + .3, opacity=.7)
    for yy in (y + 25, y + height * .52):
        c.rect(x + 18, yy, 8, 37, '#e9b46a' if warm else '#72bec5', layer=layer + .5, opacity=.6)


def _destination(c, warm=False):
    # The destination reads as an open transit platform, never a trophy/door
    # prop borrowed from the reference staircase story.
    x, y = 948, 805
    c.glow(x + 30, y, 240, '#ffbf68', .32 if warm else .22, layer=185)
    _pylon(c, 925, 720, 83, 700, warm, 205)
    c.polygon([(888, 894), (1070, 840), (1135, 890), (949, 950)],
              '#637c7a' if warm else '#355968', '#122d3a', 3, layer=238)
    c.polygon([(949, 950), (1135, 890), (1135, 924), (949, 982)],
              '#2c4a55', layer=238.2)
    # A caged navigation light is an industrial destination landmark. It is
    # deliberately not another door, portal, trophy or label from the source.
    c.glow(970, 651, 205, '#ffc76d', .52, layer=244)
    c.glow(970, 651, 90, '#ffe4a3', .42, layer=244.1)
    c.polygon([(914, 623), (938, 600), (996, 600), (1021, 623),
               (1021, 695), (914, 695)], '#db9d4e', '#19313a', 4, layer=245)
    c.rect(925, 630, 85, 61, '#ffcf79', layer=245.1)
    c.rect(935, 636, 65, 47, '#ffe4a1', layer=245.2)
    for xx in (927, 954, 982, 1008):
        c.line([(xx, 618), (xx, 695)], '#7a603d', 4, layer=245.4)
    c.line([(915, 622), (1021, 622)], '#aa8858', 7, layer=245.5)
    c.line([(909, 697), (1028, 697)], '#253b43', 12, layer=245.6)
    c.line([(915, 693), (1020, 693)], '#d9b478', 2, layer=245.7)
    c.line([(970, 599), (970, 575)], '#c8aa70', 3, layer=245.8)


def _deck(c, a, b, depth=(120, 83), layer=350, warm=False, broken=False, lights=True):
    af, bf = _add(a, depth), _add(b, depth)
    thickness = (0, 44)
    c.polygon([af, bf, _add(bf, thickness), _add(af, thickness)], '#112f3c',
              '#081d2a', 3, layer=layer)
    c.polygon([a, b, bf, af], '#526d71' if warm else '#355865',
              '#0b2733', 3.4, layer=layer + 1)
    # Long deck panels are flush. No repeated elevation or stair-like risers.
    count = max(4, round(math.dist(a, b) / 95))
    for i in range(count):
        t0, t1 = i / count + .006, (i + 1) / count - .006
        aa, bb = _p(a, b, t0), _p(a, b, t1)
        aa, bb = (aa[0] + 3, aa[1] + 2), (bb[0] - 2, bb[1] + 1)
        dd = (depth[0] - 6, depth[1] - 5)
        shade = '#617e7c' if warm else '#416774'
        c.polygon([aa, bb, _add(bb, dd), _add(aa, dd)],
                  _mix(shade, '#91aaa5', (i % 3) * .035), layer=layer + 2)
        c.line([aa, bb], '#c3c0a4' if warm else '#95b6ba', 1.4,
               layer=layer + 3, opacity=.52)
        # Fine directional scoring and sparse paint wear are registered to
        # each physical panel, unlike free screen-space random noise.
        for q in (.22, .61):
            at = _add(_p(aa, bb, q), (depth[0] * .38, depth[1] * .38))
            c.line([at, _add(at, (14 + (i % 3) * 4, -5))],
                   '#b0b8a7' if warm else '#87a5aa', .8,
                   layer=layer + 3.1, opacity=.28)
        for p in (_add(aa, (8, 10)), _add(aa, (depth[0] - 16, depth[1] - 11))):
            _bolt(c, *p, 2.3, layer + 4)
    c.line([af, bf], '#8fada9' if warm else '#6b9ba6', 2.5,
           layer=layer + 5, opacity=.92)
    for i in range(count):
        at = _p(af, bf, (i + .33) / count)
        c.polygon([_add(at, (-14, 7)), _add(at, (8, -1)),
                   _add(at, (19, 2)), _add(at, (12, 9)), _add(at, (-2, 13))],
                  '#a96e42', layer=layer + 5.2, opacity=.42 if not warm else .29)
    # The steel truss carries the visual argument: small parts make structure.
    low_a, low_b = _add(af, (0, 108)), _add(bf, (0, 108))
    _beam(c, _add(af, (0, 34)), _add(bf, (0, 34)), 13, layer + 7, warm)
    _beam(c, low_a, low_b, 13, layer + 7, warm)
    for i in range(count):
        p0, p1 = _p(af, bf, i / count), _p(af, bf, (i + 1) / count)
        u, v = _add(p0, (0, 34)), _add(p1, (0, 108))
        if i % 2:
            u, v = _add(p0, (0, 108)), _add(p1, (0, 34))
        _beam(c, u, v, 7, layer + 8, warm)
        _bolt(c, *u, 3.2, layer + 9, lights and warm)
    if lights:
        for i in range(1, count + 1):
            p = _p(af, bf, i / (count + 1))
            c.glow(p[0], p[1] + 18, 31, '#ffbb66' if warm else '#6cdae2', .13,
                   layer=layer + 10)
            c.line([(p[0] - 8, p[1] + 18), (p[0] + 7, p[1] + 12)],
                   '#ffce82' if warm else '#96e3e8', 2.6, layer=layer + 11, opacity=.88)
    if broken:
        # Uneven edges, torn flange and one curled strap signal structural
        # failure; no hundreds of arbitrary particles.
        c.polygon([b, _add(b, (-25, 19)), _add(b, (22, 31)),
                   _add(b, (57, 37)), _add(b, (46, 59)), bf,
                   _add(bf, (7, 15)), _add(b, (51, 66))],
                  '#163845', '#8b9c99', 1.8, layer=layer + 12)
        c.line([_add(bf, (-10, 35)), _add(bf, (16, 62)), _add(bf, (37, 64))],
               '#6b8b90', 6, layer=layer + 13)
    return {'back_start': a, 'back_end': b, 'front_start': af, 'front_end': bf}


def _cable(c, points, layer=300, warm=False, width=4):
    c.line(points, '#081f2b', width + 3, layer=layer)
    c.line(points, '#b9ad89' if warm else '#547e8b', width, layer=layer + .1)
    c.line([(x - .6, y - 1) for x, y in points], '#d1c4a1' if warm else '#8cb5be',
           1, layer=layer + .2, opacity=.5)


def _rain(c, scene_id):
    if scene_id == 3:
        return
    rng = random.Random(44900 + scene_id)
    count = 88 if scene_id == 2 else 58
    for i in range(count):
        x, y = rng.uniform(-80, 1160), rng.uniform(330, 1910)
        length = rng.uniform(18, 49)
        c.line([(x, y), (x - length * .45, y + length)], '#9ed4d7',
               rng.uniform(.6, 1.15), layer=185 if i % 3 else 1000,
               opacity=rng.uniform(.12, .27))


def _fractures(c, center, size, count=7, layer=520, hologram=False):
    rng = random.Random(763 + count)
    for i in range(count):
        x = center[0] + rng.uniform(-size, size)
        y = center[1] + rng.uniform(-size * .2, size * 1.8)
        angle = rng.uniform(-2.5, 2.5)
        length = rng.uniform(14, 42)
        d = (math.cos(angle) * length, math.sin(angle) * length)
        points = [(x, y), (x + d[0], y + d[1]),
                  (x + d[0] * .3 - d[1] * .45, y + d[1] * .3 + d[0] * .45)]
        color = '#f46690' if hologram else '#607e86'
        c.polygon(points, color, '#ffb4ca' if hologram else '#9bb6b7',
                  1, layer=layer + i * .01, opacity=.32 if hologram else .88)


def build_world(canvas, scene_id: int):
    """Draw one authored keyframe world and return screen-space actor anchors.

    scene_id: 0=hook, 1=false shortcut, 2=real rebuilding, 3=shared payoff.
    The returned pose hints are suggestions; the parent owns the actual rig.
    """
    c = canvas
    if isinstance(scene_id, str):
        scene_id = {'A': 0, 'B': 1, 'C': 2, 'D': 3}[scene_id.upper()]
    assert scene_id in (0, 1, 2, 3), scene_id
    dawn, storm = scene_id == 3, scene_id == 2
    _sky(c, dawn, storm)
    _city(c, dawn)
    _water(c, dawn, storm)
    _destination(c, dawn)
    _pylon(c, 72, 455, 88, 1155, dawn, 215)
    cable_points = []
    for i in range(33):
        t = i / 32
        cable_points.append((112 + 858 * t, 474 + 244 * t + math.sin(math.pi * t) * 350))
    _cable(c, cable_points, 287, dawn)
    _cable(c, [(128, 474), (303, 1063), (460, 1198)], 290, dawn, 3)
    for x, y in [(214, 633), (303, 757), (411, 868)]:
        _cable(c, [(x, y), (x, 1335 - x * .39)], 293, dawn, 1.7)
    common = {'scene_id': scene_id, 'safe_text_zone': (80, 180, 950, 510),
              'destination': (970, 780), 'actor_layer': 750}
    if scene_id == 0:
        _deck(c, (-130, 1290), (490, 1070), (115, 80), broken=True)
        _deck(c, (845, 914), (1210, 786), (115, 80), layer=335, lights=False)
        _cable(c, [(603, 1154), (655, 1202), (649, 1300)], 535, False, 3)
        _fractures(c, (690, 1300), 80, 6, 548)
        c.glow(575, 1130, 145, '#69d9df', .16, layer=540)
        anchors = {'hand_contact': (600, 1145), 'head_hint': (640, 1250),
                   'hip_hint': (600, 1380), 'feet_hint': [(570, 1510), (705, 1465)],
                   'hero_scale': 1.05, 'pose': 'hanging',
                   'broken_edge': (605, 1150), 'horizon': 1270}
    elif scene_id == 1:
        _deck(c, (-150, 1410), (385, 1205), (122, 87), broken=True)
        _deck(c, (848, 997), (1220, 853), (115, 80), layer=335, lights=False)
        # A translucent, weightless surface visibly comes apart. It must not
        # look like the solid steel later built in scene C/D.
        c.glow(646, 1110, 270, '#ed4e91', .23, layer=485)
        points = [(410, 1150), (835, 988), (938, 1047), (610, 1194)]
        c.polygon(points, '#b12d76', '#fa89b6', 2.4, layer=495, opacity=.24)
        for k in range(8):
            t = k / 7
            a, b = _p(points[0], points[1], t), _p(points[3], points[2], t)
            c.line([a, b], '#fa93bf', 1.4, layer=497, opacity=.48)
        c.line([(600, 1078), (641, 1110), (614, 1144), (694, 1159)],
               '#ffd3e7', 2.3, layer=500, opacity=.88)
        c.line([(641, 1110), (712, 1099), (748, 1063)], '#ffd3e7', 1.8, layer=500.1, opacity=.8)
        _fractures(c, (645, 1160), 135, 13, 520, True)
        anchors = {'foot_contact': (640, 1134), 'head_hint': (610, 850),
                   'hip_hint': (600, 1000), 'feet_hint': [(640, 1134), (528, 1068)],
                   'hero_scale': .98, 'pose': 'shortcut_break',
                   'shortcut_label': (657, 769), 'horizon': 1270}
    elif scene_id == 2:
        _deck(c, (-140, 1434), (517, 1185), (118, 80), broken=True)
        _deck(c, (823, 1025), (1220, 877), (115, 80), layer=335, lights=False)
        # The new section is physical, riveted and load-bearing. A triangular
        # brace gives a readable improvement over the fragile shortcut.
        _beam(c, (610, 1297), (915, 1103), 18, 485)
        _beam(c, (610, 1297), (758, 1363), 17, 486)
        _beam(c, (758, 1363), (915, 1103), 17, 486)
        _beam(c, (652, 1197), (758, 1363), 14, 488, True)
        for p in [(610, 1297), (758, 1363), (915, 1103)]:
            _bolt(c, *p, 8, 492, True)
        _steel_plate(c, [(613, 1208), (818, 1126), (843, 1151), (636, 1232)], 496)
        _bolt(c, 650, 1195, 10, 540, True)
        c.glow(650, 1195, 170, '#ffc56b', .31, layer=539)
        # A few small welding sparks, not a large burst hiding the hands.
        for a, b in [((670,1180),(682,1166)),((674,1202),(691,1208)),((640,1177),(636,1167)),((657,1218),(662,1231))]:
            c.line([a,b], '#ffe3a0', 2, layer=546, opacity=.9)
        _steel_plate(c, [(240, 1367), (337, 1330), (373, 1360), (274, 1398)], 525)
        anchors = {'repair_contact': (650, 1195), 'head_hint': (470, 1040),
                   'hip_hint': (470, 1160), 'feet_hint': [(420, 1280), (550, 1280)],
                   'hero_scale': .96, 'pose': 'kneel_rebuild',
                   'tool_base': (290, 1355), 'horizon': 1270}
    else:
        _deck(c, (-180, 1430), (1230, 885), (130, 100), warm=True, lights=True)
        # The complete cable is now held by the repaired structure, and warm
        # spaced lamps give a readable route from helper to destination.
        _cable(c, [(125, 731), (342, 995), (578, 1092), (794, 1019), (965, 717)],
               510, True, 3.4)
        for x, y, end in [(342,995,1262),(470,1066,1213),(578,1092,1170),(794,1019,1088)]:
            _cable(c, [(x,y),(x,end)], 512, True, 1.7)
        c.glow(692, 1138, 250, '#e7bd75', .13, layer=535)
        anchors = {'head_hint': (690, 900), 'hip_hint': (702, 1055),
                   'feet_hint': [(690, 1170), (750, 1148)],
                   'help_hand': (575, 1090), 'hero_scale': .97, 'pose': 'help_back',
                   'secondary': {'head': (420, 1080), 'hip': (420, 1198),
                                 'feet': [(395, 1288), (448, 1266)],
                                 'hand_contact': (575, 1090)}, 'horizon': 1270}
    _rain(c, scene_id)
    return {**common, **anchors}
