"""Deterministic 2.5D staircase and dark backdrop for Discipline.

All geometry is expressed in the unzoomed 1080 x 1920 image plane.  The
orchestrator applies camera() once to the entire scene.  foot() takes a world
step index, not an index relative to the scrolling camera.  No external assets,
random process state, physics cache, or frame history is required.
"""

from __future__ import annotations

import math
import random


WIDTH = 1080
HEIGHT = 1920
WORLD_TOP_STEP = 46


def _mix(a, b, t):
    t = min(1.0, max(0.0, t))
    aa = tuple(int(a[i:i + 2], 16) for i in (1, 3, 5))
    bb = tuple(int(b[i:i + 2], 16) for i in (1, 3, 5))
    return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(aa, bb))


def _point(a, b, t):
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)


def _linear_keys(frame, keys):
    if frame <= keys[0][0]:
        return float(keys[0][1])
    for (f0, a), (f1, b) in zip(keys, keys[1:]):
        if frame <= f1:
            return a + (b - a) * ((frame - f0) / (f1 - f0))
    return float(keys[-1][1])


def _smooth_keys(frame, keys):
    if frame <= keys[0][0]:
        return float(keys[0][1])
    for (f0, a), (f1, b) in zip(keys, keys[1:]):
        if frame <= f1:
            t = (frame - f0) / (f1 - f0)
            t = t * t * (3 - 2 * t)
            return a + (b - a) * t
    return float(keys[-1][1])


DEFAULT_PROGRESS = (
    (0, 0.0), (96, 5.5), (174, 9.7), (366, 18.8), (432, 20.0),
    (522, 24.0), (684, 25.5), (786, 29.6), (858, 32.6),
    (948, 35.8), (1050, 40.1111), (1080, 43.6429), (1092, 44.5), (1106, 45.25),
)


class Stage:
    """A world-locked staircase with deterministic background animation."""

    world_top_step = WORLD_TOP_STEP
    step_dx = 64.0
    step_dy = -42.0

    def __init__(self, frame: int, progress: float | None = None):
        self.frame = int(frame)
        self.progress = (
            _linear_keys(self.frame, DEFAULT_PROGRESS)
            if progress is None else float(progress)
        )
        # The final source shot looks down into deeper treads/landing while
        # pulling back.  Fit the back/front projection independently; leave
        # contact targets in the established world-step coordinate system.
        z = self.camera()["zoom"]
        back_amount = _smooth_keys(self.frame, ((960, 0.0), (1000, 1.0), (1106, 1.0)))
        front_amount = _smooth_keys(self.frame, ((1044, 0.0), (1080, 1.0), (1106, 1.0)))
        self._projection_back_lift = 80.0 * back_amount / z
        self._projection_front_offset = (32.0 * front_amount / z, -17.0 * front_amount / z)

    def set_progress(self, progress):
        self.progress = float(progress)
        return self

    def foot(self, step_index, lane=0.5):
        """Return a planted contact point on a named world step.

        lane=0.5 is the character lane calibrated to (276,1289) at step0,
        progress0.  Lane changes move along the visible tread depth.  The
        endpoint after the last step follows the level landing.
        """
        k = float(step_index)
        rel = k - self.progress
        x = 276.0 + self.step_dx * rel
        y = 1289.0 + self.step_dy * rel
        if k > self.world_top_step:
            y += -self.step_dy * (k - self.world_top_step)
            y -= 4.0 * (k - self.world_top_step)
        depth = float(lane) - 0.5
        return (x + 36.0 * depth, y + 148.0 * depth)

    def tread(self, step_index):
        # Fit to twelve visible F0000 corners, rather than using a parallel
        # parallelogram.  The photographed/drawn projection has a stronger
        # horizontal step pitch at the front edge than at the back edge.
        # Examples (back/front): step0 (215,1227)/(249,1375), step3
        # (401,1119)/(480,1235), step6 (585,1011)/(704,1099), step9
        # (768,905)/(925,963).  Coordinates are approximate source annotations.
        r = float(step_index) - self.progress
        bl = self._back_corner(r)
        fl = self._front_corner(r)
        next_bl = self._back_corner(r + 1.0)
        next_fl = self._front_corner(r + 1.0)
        br = (next_bl[0], next_bl[1] + 33.0 - r * 0.07)
        fr = (next_fl[0], next_fl[1] + 42.0 - r * 0.10)
        return (bl, br, fr, fl)

    def _back_corner(self, r):
        return (
            214.4848 + 62.9961 * r - 0.179443 * r * r,
            1228.3073 - 36.7422 * r + 0.082690 * r * r - self._projection_back_lift,
        )

    def _front_corner(self, r):
        return (
            249.2 + 77.566667 * r - 0.277778 * r * r + self._projection_front_offset[0],
            1375.8286 - 47.380952 * r + 0.174603 * r * r + self._projection_front_offset[1],
        )

    def camera(self, frame=None):
        """Source-fitted screen camera for the current authored pose rig.

        These shot keys are image-space compensation, not recovered original
        camera metadata. White-head centroids/diameters were measured from the
        supplied MP4; flash/occlusion keys were inspected separately. This fit
        is intentionally sparse and interpolated rather than following noisy
        component detections frame by frame. Labels retain fixed pixel size.
        """
        f = self.frame if frame is None else int(frame)
        keys = (
            (0, 1.0, 5.3918, -0.0252),
            (30, 1.048, 33.2102, 4.8649),
            (60, 1.105, 59.8543, 9.5675),
            (90, 1.143, 76.3527, 11.0534),
            (120, 1.143, 42.8355, 24.4221),
            (180, 1.124, 16.7751, 30.5724),
            (210, 1.181, 170.0476, 44.4192),
            (240, 1.2, 261.0745, 65.6274),
            (270, 1.16, 74.2432, 66.1915),
            (300, 1.6, 423.7358, -0.3223),
            (330, 1.867, 394.9998, 119.2472),
            (360, 1.01, 214.1782, 4.6124),
            (390, 1.105, 82.928, 18.0611),
            (420, 1.333, 244.8803, 87.8599),
            (450, 1.2, 132.8612, 68.4132),
            (480, 1.314, 106.4356, 58.418),
            (510, 0.99, 65.0637, 46.5996),
            (540, 1.429, 223.7723, 34.0164),
            (570, 1.524, 320.8138, 115.2178),
            (576, 1.6, 132.4851, 83.3279),
            (600, 1.9, 371.3645, 31.9437),
            (630, 1.314, 228.4506, 58.0904),
            (690, 1.01, 0.2842, 71.5102),
            (720, 1.257, 92.7931, 60.3827),
            (736, 1.24, 139.1648, 66.4515),
            (750, 1.238, 17.4383, 45.8767),
            (780, 1.105, 52.5279, 73.0362),
            (810, 1.18, 155.6676, 77.3784),
            (840, 1.219, 88.5463, 82.0184),
            (870, 1.01, 52.6685, 57.5211),
            (900, 1.048, 51.5365, 79.245),
            (930, 1.05, 74.796, 57.3003),
            (960, 1.124, 88.5151, 64.4241),
            (990, 1.543, 245.3839, 149.3071),
            (1021, 1.8, 160.736, 236.1274),
            (1044, 0.9520, 318.6505, -22.5249),
            (1050, 0.9140, 204.3514, -20.7310),
            (1060, 0.8950, 80.0192, 9.9614),
            (1070, 0.8000, 36.0503, 10.3885),
            (1080, 0.7800, 22.7441, 17.3939),
            (1092, 0.7800, 22.7853, 20.6103),
            (1106, 0.7800, 22.7853, 20.6103),
        )
        z = _smooth_keys(f, [(k[0], k[1]) for k in keys])
        dx = _smooth_keys(f, [(k[0], k[2]) for k in keys])
        dy = _smooth_keys(f, [(k[0], k[3]) for k in keys])
        return {
            "zoom": z, "cx": 540.0, "cy": 1160.0,
            "dx": dx, "dy": dy, "shake_x": 0.0, "shake_y": 0.0,
        }

    def _draw_background(self, canvas):
        canvas.polygon([(-2400, -2000), (3500, -2000), (3500, 3500),
                        (-2400, 3500)], "#08131c", layer=-120)

        # Faint cool illumination preserves details in the nearly black set.
        for i in range(30):
            y0 = -1200 + i * 160
            y1 = y0 + 162
            t = abs((y0 + 80 - 950) / 2100)
            color = _mix("#0d121b", "#050810", min(1.0, t) * 0.65)
            canvas.polygon([(-2400, y0), (3500, y0), (3500, y1),
                            (-2400, y1)], color, layer=-119)

        # Faceted upright dark bands: source-like atmosphere without furniture.
        # Slow parallax uses absolute progress, and never randomizes per frame.
        scroll = -self.progress * 7.0
        rng = random.Random(20031)
        x = -2400.0
        while x < 3600:
            width = rng.uniform(70, 215)
            bend = rng.uniform(-28, 28)
            shade = rng.choice(("#010711", "#0b111b", "#10151f",
                                "#020a12", "#040b14", "#0d131d"))
            xx = x + scroll
            canvas.polygon([
                (xx, -1800), (xx + width, -1800),
                (xx + width + bend, 600), (xx + width - bend * 0.7, 3000),
                (xx + bend * 0.5, 3000), (xx - bend, 700),
            ], shade, layer=-115)
            slim = max(7.0, width * rng.uniform(0.09, 0.25))
            canvas.polygon([
                (xx, -1800), (xx + slim, -1800),
                (xx + slim - bend, 700), (xx + slim + bend * 0.5, 3000),
                (xx + bend * 0.5, 3000), (xx - bend, 700),
            ], _mix(shade, "#02050b", 0.32), layer=-114)
            x += width

        # Distant steel ribs and mullioned panels stay behind the action plane.
        for i in range(-7, 10):
            x = i * 385 - self.progress * 11.5
            canvas.polygon([(x, -1600), (x+102, -1600), (x+122, 3100), (x-22, 3100)],
                           '#11262e', layer=-113, opacity=.88)
            canvas.line([(x+83, -1600), (x+101, 3100)], '#35525a', 5,
                        layer=-112.8, opacity=.60)
            canvas.line([(x+8, -1600), (x-12, 3100)], '#061018', 12,
                        layer=-112.7, opacity=.93)
            for y in (365, 910, 1455):
                canvas.polygon([(x+116,y),(x+356,y-24),(x+356,y+186),(x+116,y+226)],
                               '#10242e', '#294751', 2, layer=-112.6, opacity=.75)
                canvas.line([(x+130,y+206),(x+346,y+168)], '#42636a', 1.6,
                            layer=-112.5, opacity=.55)
            canvas.line([(x+94, -340), (x+99, 935)], '#70b2b4', 2,
                        layer=-112.4, opacity=.40)
        canvas.glow(668, 730, 670, '#4a838d', intensity=.16, layer=-112.2)

        # Soft low-frequency shading over the bands keeps them from reading as
        # uniformly coloured cut paper.  Small opacity increments avoid the
        # visible horizontal stripes present in the initial backend proof.
        for i in range(110):
            y0 = -600 + i * 30.0
            y1 = y0 + 30.1
            center_distance = abs((y0 + 15.0 - 1050.0) / 1750.0)
            alpha = min(0.31, 0.07 + 0.22 * center_distance ** 1.5)
            canvas.polygon([(-2400, y0), (3500, y0), (3500, y1),
                            (-2400, y1)], "#01040a", opacity=alpha, layer=-111)
        for i in range(35):
            width = 12.0
            left = i * width
            alpha = 0.28 * (1.0 - i / 35.0) ** 2
            canvas.polygon([(left, -1700), (left + width + 0.1, -1700),
                            (left + width + 0.1, 3100), (left, 3100)],
                           "#010309", opacity=alpha, layer=-110)
            right = 1080.0 - left
            canvas.polygon([(right - width - 0.1, -1700), (right, -1700),
                            (right, 3100), (right - width - 0.1, 3100)],
                           "#010309", opacity=alpha, layer=-110)

        # Sparse floating dust, deterministic over the whole production.
        rng = random.Random(707)
        for i in range(230):
            x = rng.uniform(-1000, 2200)
            y = rng.uniform(-700, 2800)
            speed = rng.uniform(0.07, 0.22)
            radius = rng.uniform(0.65, 2.1)
            x += math.sin(self.frame * 0.006 + i * 1.71) * 6.0
            y -= self.frame * speed
            y = ((y + 900) % 3900) - 900
            color = rng.choice(("#687079", "#707680", "#96979a"))
            canvas.circle(x, y, radius, color, opacity=rng.uniform(0.17, 0.38),
                          layer=-105)

    def _front_top_at(self, x):
        top_front = self.tread(self.world_top_step)[3]
        if x >= top_front[0]:
            a = self.tread(self.world_top_step)[3]
            return a[1] - 0.0625 * (x - a[0])
        # Inverse of the monotonic front-edge projection in this image range.
        projected_x = x - self._projection_front_offset[0]
        discriminant = 77.566667 ** 2 - 4.0 * 0.277778 * (projected_x - 249.2)
        rel = 2.0 * (projected_x - 249.2) / (77.566667 + math.sqrt(max(1, discriminant)))
        k = math.floor(rel + self.progress)
        _, _, b, a = self.tread(k)
        t = (x - a[0]) / max(1.0, b[0] - a[0])
        return a[1] + (b[1] - a[1]) * t

    def _draw_side(self, canvas, first, last):
        profile = []
        for k in range(first, last + 1):
            _, _, fr, fl = self.tread(k)
            profile.extend((fl, fr))
        if last >= self.world_top_step:
            a = self.tread(self.world_top_step)[3]
            profile.append((3500, a[1] - (3500 - a[0]) / 16.0))
        else:
            a = profile[-1]
            profile.append((3500, a[1]))
        wall = profile + [(3500, 3500), (-2400, 3500)]
        canvas.polygon(wall, "#1d2028", layer=-75)

        # Smooth falloff sampled every 16 px (not the initial 130 px bands).
        # Source face is around #1d2028 in the middle and almost black at foot.
        for i in range(140):
            y0 = 1050 + i * 16.0
            y1 = y0 + 16.2
            t = max(0.0, min(1.0, (y0 - 1380.0) / 620.0))
            t = t * t * (3.0 - 2.0 * t)
            shade = _mix("#1d2028", "#070c14", t)
            xs = list(range(-2000, 3401, 40))
            pts = [(x, max(y0, self._front_top_at(x) + 2)) for x in xs
                   if self._front_top_at(x) < y1]
            if len(pts) >= 2:
                canvas.polygon(pts + [(pts[-1][0], y1), (pts[0][0], y1)],
                               shade, layer=-74)

        # Masonry courses run with mild perspective.  Individual seams are
        # clipped above the stair silhouette; no seam crosses a tread face.
        phase_y = (self.progress * 42.0) % 200.0
        for row in range(-6, 20):
            base_y = 1260.0 + row * 200.0 + phase_y
            pts = []
            for x in range(-2200, 3501, 24):
                y = base_y - (x - 540) * 0.055
                if y > self._front_top_at(x) + 6:
                    pts.append((x, y))
                elif len(pts) > 1:
                    canvas.line(pts, "#0c1119", 2.1, layer=-70, opacity=0.8)
                    pts = []
                else:
                    pts = []
            if len(pts) > 1:
                canvas.line(pts, "#0c1119", 2.1, layer=-70, opacity=0.8)

            offset = (row % 2) * 235 - (self.progress * 64.0) % 470
            for col in range(-6, 10):
                x = col * 470.0 + offset
                top_y = base_y - (x - 540) * 0.055
                bottom_y = top_y + 200
                top_y = max(top_y + 1.0, self._front_top_at(x) + 5.0)
                if bottom_y > top_y:
                    canvas.line([(x, top_y), (x, bottom_y)], "#10151d", 2.0,
                                layer=-69, opacity=0.85)

    def _draw_step(self, canvas, k):
        bl, br, fr, fl = self.tread(k)
        layer = -45 + k * 0.0005

        # Tread is a softly shaded parallelogram.  The bright near-left strip
        # remains much narrower than the surface, as in the reference.
        strips = 28
        for i in range(strips):
            t0, t1 = i / strips, (i + 1) / strips
            tm = (t0 + t1) / 2
            light = 0.22 + 0.59 * math.sin(math.pi * (tm * 0.88 + 0.08))
            shade = _mix("#2e4451", "#6c8a92", light)
            canvas.polygon([_point(bl, br, t0), _point(bl, br, t1),
                            _point(fl, fr, t1), _point(fl, fr, t0)],
                           shade, layer=layer)

        # Gentle shadow along the back edge, with no photoreal texture noise.
        for j in range(3):
            t0, t1 = j * 0.014, (j + 1) * 0.014
            canvas.polygon([_point(bl, fl, t0), _point(br, fr, t0),
                            _point(br, fr, t1), _point(bl, fl, t1)],
                           "#343842", layer=layer + 0.01,
                           opacity=0.25 * (1 - j / 4))

        # Vertical riser between the lower tread and its higher neighbour.
        if k < self.world_top_step:
            next_bl, _, _, next_fl = self.tread(k + 1)
            for i in range(7):
                t0, t1 = i / 7, (i + 1) / 7
                shade = _mix("#42616d", "#142530", i / 6)
                canvas.polygon([_point(next_bl, br, t0),
                                _point(next_fl, fr, t0),
                                _point(next_fl, fr, t1),
                                _point(next_bl, br, t1)],
                               shade, layer=layer + 0.02)

        # Inset anti-slip plates and a narrow bronze nosing follow the tread plane.
        for depth in (.15, .48, .82):
            a = _point(bl, fl, depth)
            b = _point(br, fr, depth)
            canvas.line([_point(a, b, .18), _point(a, b, .82)], '#253d48', 1,
                        layer=layer+.036, opacity=.48)
        canvas.line([bl, fl], "#aa794f", 5.2, layer=layer + 0.04, opacity=0.79)
        canvas.line([bl, fl], "#e8bc83", 2.1, layer=layer + 0.05)
        canvas.line([fl, fr], "#7e9a9f", 1.4, layer=layer + 0.06, opacity=0.86)
        canvas.line([br, fr], "#121820", 1.0, layer=layer + 0.06, opacity=0.75)

    def _draw_landing(self, canvas):
        bl, br, fr, fl = self.tread(self.world_top_step)
        # Finish platform extends horizontally in world height, with the same
        # slight projection slope as a tread's back/front edge.
        width = 2300.0
        end_back = (bl[0] + width, bl[1] - width / 16)
        end_front = (fl[0] + width, fl[1] - width / 16)
        strips = 14
        for i in range(strips):
            t0, t1 = i / strips, (i + 1) / strips
            shade = _mix("#494e60", "#8a8791", math.sin(math.pi * (i + 0.5) / strips) * 0.53)
            canvas.polygon([_point(bl, fl, t0), _point(end_back, end_front, t0),
                            _point(end_back, end_front, t1), _point(bl, fl, t1)],
                           shade, layer=-35)
        canvas.line([bl, fl], "#d4cdb7", 2.2, layer=-34)
        canvas.line([fl, end_front], "#6c6f7c", 1.5, layer=-34)

        # End light grows into frame only when the final landing is near.
        if self.frame < 1010:
            return
        fade = min(1.0, max(0.0, (self.frame - 1010) / 64.0))
        center_x = bl[0] + 500
        bottom_y = fl[1] - 26
        canvas.glow(center_x, bottom_y - 60, 430, "#ede7d8",
                    intensity=0.045 * fade, layer=-29)
        for shift, width, alpha, col in (
            (-245, 185, 0.055, "#d6d2c8"), (-100, 245, 0.085, "#d6d0c2"),
            (60, 180, 0.115, "#e4dcc9"), (185, 150, 0.070, "#d0c8ba"),
        ):
            x = center_x + shift
            canvas.polygon([(x - width * 0.62, -1000),
                            (x + width * 0.6, -1000),
                            (x + width * 0.82, bottom_y),
                            (x - width * 0.86, bottom_y + 22)],
                           col, opacity=alpha * fade * 0.18, layer=-27)
        # The wide landing reveals an architectural opening and its reflected light.
        door_x = bl[0] + 440
        door_y = _point(bl, fl, .36)[1] - (door_x-bl[0])/16
        amber = "#ffd293"
        canvas.glow(door_x, door_y-225, 450, "#f0ac65", intensity=.29*fade, layer=-31)
        aperture = [(door_x-132,door_y),(door_x-132,door_y-309),(door_x-98,door_y-385),
                    (door_x-41,door_y-429),(door_x+41,door_y-429),(door_x+98,door_y-385),
                    (door_x+132,door_y-309),(door_x+132,door_y)]
        canvas.polygon(aperture, '#996c50', '#d1a280', 7, layer=-29, opacity=fade*.85)
        inner = [(door_x+(x-door_x)*.89, door_y+(y-door_y)*.95) for x,y in aperture]
        canvas.polygon(inner, amber, '#ffe3b6', 3, layer=-28, opacity=fade*.96)
        canvas.glow(door_x, door_y-230, 228, '#fff4ce', intensity=.62*fade, layer=-25)
        front = (door_x, fl[1]-(door_x-fl[0])/16)
        canvas.polygon([(door_x-115,door_y),(door_x+115,door_y),(front[0]+220,front[1]-2),
                        (front[0]-310,front[1]-2)], amber, layer=-24, opacity=.24*fade)

    def draw(self, canvas):
        """Draw the stage.  Characters, effects and labels belong to caller."""
        self._draw_background(canvas)
        first = math.floor(self.progress) - 17
        last = min(math.floor(self.progress) + 25, self.world_top_step)
        self._draw_side(canvas, first, last)
        for k in range(first, last + 1):
            self._draw_step(canvas, k)
        if last >= self.world_top_step:
            self._draw_landing(canvas)


def draw_stage(canvas, frame, progress=None):
    stage = Stage(frame, progress)
    stage.draw(canvas)
    return stage

