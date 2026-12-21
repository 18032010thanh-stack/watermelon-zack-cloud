"""Planar takeoff, ballistic flight, compression and recovery in scene units."""
from math import ceil, pi, sin, cos, sqrt

from motion import FEET, FPS, pulse, ramp, unit

JUMP_FRAMES = 144


class Jump:
    def __init__(self, profile, speed=1, stride=1, amplitude=1):
        self.profile = profile
        self.params = profile["jump"]
        self.speed = speed
        self.amplitude = amplitude
        self.takeoff = self.params["takeoff"] / FPS
        self.flight = self.params["flight"] / FPS * sqrt(amplitude)
        self.touch = self.takeoff + self.flight
        self.distance = self.params["distance"] * stride

    def sample(self, seconds):
        t = seconds * self.speed
        p = self.params
        body = self.profile
        u = unit((t - self.takeoff) / self.flight)
        airborne = 0 < u < 1
        # Gravity is expressed in authored seconds. Retime the whole performance together.
        rise = 4.905 * self.flight**2 * u * (1-u)
        fold = sin(pi*u)**2
        prepare = pulse(t, self.takeoff - p["windup"], self.takeoff - 0.125, self.takeoff)
        compression = pulse(t, self.touch, self.touch + 0.155, self.touch + p["settle"])
        bounce = pulse(t, self.touch + 0.16, self.touch + p["settle"], self.touch + p["settle"] + 0.17)
        load = self.amplitude * (p["dip"]*prepare + p["absorb"]*compression)
        # Enter and exit flight at the airborne horizontal velocity.
        lead = 0.065 * self.distance / self.flight
        wind = unit((t - self.takeoff + 0.13) / 0.13)
        stop = unit((t - self.touch) / 0.13)
        root = lead * (wind**2 - 1) + self.distance*u + lead*(2*stop-stop**2)
        stance = self.distance * u + lead * (2*u-1)
        hip = body["hip"] + body["idle_rise"] + rise - load + 0.026*bounce
        feet = {}
        for index, side in enumerate(FEET):
            spread = p["split"][index] * fold
            x = stance + body["stance"][index] + spread
            lift = rise + p["tuck"][index]*fold*self.amplitude
            feet[side] = (x, lift, not airborne)
            length = sum(body["leg"]) - 0.01
            hip = min(hip, lift + body["stroke"]/2 + sqrt(max(0, length**2 - (x-root)**2)))
        launch = pulse(t, self.takeoff-0.14, self.takeoff+0.055, self.touch)
        lean = p["lean"]*launch + 33*prepare + p["recoil"]*compression - 3*bounce
        angle = lean*pi/180
        sx = root + body["torso"]*sin(angle)
        sy = hip + body["torso"]*cos(angle)
        swing = pulse(t, self.takeoff-0.18, self.takeoff+0.09, self.touch+0.02)
        hands = {}
        for i, side in enumerate(FEET):
            x, y = body["hands"]["hold"][i]
            reach = p["reach"][i]
            x += (reach[0]-x) * swing - (0.32-0.1*i)*prepare + (0.38-0.2*i)*compression
            y += (reach[1]-y) * swing + 0.23*prepare + 0.28*compression
            factor = min(1, (sum(body["arm"])-0.02) / max(0.01, sqrt(x*x+y*y)))
            hands[side] = (sx+x*factor, sy+y*factor)
        return dict(root=root, hip=hip, lean=lean, head_tilt=lean*0.48+7*compression,
                    feet=feet, hands=hands, prop=None, grip=False, rise=rise, airborne=airborne)


RUN_FRAMES = 204


class RunJump(Jump):
    """Retarget the Madness run-up, flight and exit to each rig's beat schedule."""

    def __init__(self, profile, speed=1, stride=1, amplitude=1):
        super().__init__(profile, speed, stride, amplitude)
        # Compress timing differences between standalone jumps to leave room for both runs.
        self.takeoff = 1.12 + 0.57 * (self.takeoff - 23/FPS)
        self.touch = self.takeoff + self.flight
        self.velocity = self.distance / self.flight
        self.end = (RUN_FRAMES-1) / FPS
        self.approach = self.takeoff * self.velocity * 0.60
        beats = profile["advance"]["beats"]
        self.steps = []
        for start, finish, rhythm in ((0, self.takeoff, beats[:4]),
                                      (self.touch, self.end, beats[-4:])):
            count = max(4, ceil(self.velocity * (finish-start) / 0.36))
            rhythm = [rhythm[i % len(rhythm)] for i in range(count)]
            for i, beat in enumerate(rhythm):
                left = start + (finish-start)*sum(rhythm[:i])/sum(rhythm)
                right = left + (finish-start)*beat/sum(rhythm)
                self.steps.append((left, right, FEET[i % 2]))

    def travel(self, t):
        if t < self.takeoff:
            u = unit(t / self.takeoff)
            return self.velocity * self.takeoff * (0.2*u + 0.4*u*u)
        if t <= self.touch:
            return self.approach + self.velocity*(t-self.takeoff)
        duration = self.end-self.touch
        u = unit((t-self.touch)/duration)
        # Integrate a braking impulse followed by a renewed drive.
        return self.approach + self.distance + self.velocity*duration*(u - 0.82*u*u + 0.48*u**3)

    def foothold(self, side, start, end):
        if start == 0 or abs(start-self.touch)<1e-6:
            center = start
        elif abs(end-self.takeoff)<1e-6 or abs(end-self.end)<1e-6:
            center = end
        else:
            center = (start+end)/2
        offset = self.profile["stance"][FEET.index(side)]
        return self.travel(center) + offset

    def support(self, t, side):
        start, end = (0, self.takeoff) if t <= self.takeoff else (self.touch, self.end)
        swings = [(a,b) for a,b,leg in self.steps if leg==side and a >= start and b <= end+1e-6]
        for i, (a,b) in enumerate(swings):
            x = self.foothold(side,start,a)
            if t <= a:
                return x, 0, True
            if t < b:
                next_start = swings[i+1][0] if i+1 < len(swings) else end
                target = self.foothold(side,b,next_start)
                u = (t-a)/(b-a)
                lift = self.profile["advance"]["lift"] * self.amplitude * sin(pi*u)**2
                return x + (target-x)*ramp(u,0,1), lift, False
            start = b
        return self.foothold(side,start,end), 0, True

    def sample(self, seconds):
        t = seconds*self.speed
        pose = super().sample(seconds)
        body = self.profile
        root = self.travel(t)
        old_root = pose["root"]
        if pose["airborne"]:
            pose["feet"] = {side: (root+body["stance"][i]+self.params["split"][i]*
                                  sin(pi*(t-self.takeoff)/self.flight)**2, pose["feet"][side][1], False)
                            for i,side in enumerate(FEET)}
        else:
            pose["feet"] = {side:self.support(t,side) for side in FEET}
        weight = 1-ramp(t,self.takeoff-0.38,self.takeoff-0.10) + ramp(t,self.touch+0.10,self.touch+0.41)
        wave = 0
        for a,b,side in self.steps:
            if a <= t <= b:
                wave = (1 if side=="near" else -1)*sin(pi*(t-a)/(b-a))
                break
        gait = body["advance"]
        lean = pose["lean"] + weight*(gait["lean"]-pose["lean"])
        hip = pose["hip"] + weight*(body["hip"]-body["bounce"]*abs(wave)-pose["hip"])
        for x, lift, _ in pose["feet"].values():
            limit = (sum(body["leg"])-0.01)**2 - (x-root)**2
            hip = min(hip,lift+body["stroke"]/2+sqrt(max(0,limit)))
        old_angle = pose["lean"]*pi/180
        angle = lean*pi/180
        for i,side in enumerate(FEET):
            x,y = pose["hands"][side]
            dx = x-old_root-body["torso"]*sin(old_angle)
            dy = y-pose["hip"]-body["torso"]*cos(old_angle)
            run_x,run_y = body["hands"]["advance"]
            run_x += (2*i-1)*wave*gait["swing"]*self.amplitude
            dx += weight*(run_x-dx)
            dy += weight*(run_y-dy)
            scale = min(1,(sum(body["arm"])-0.02)/max(0.01,sqrt(dx*dx+dy*dy)))
            pose["hands"][side] = (root+body["torso"]*sin(angle)+dx*scale,
                                   hip+body["torso"]*cos(angle)+dy*scale)
        pose.update(root=root, hip=hip, lean=lean, head_tilt=pose["head_tilt"]+weight*0.25*lean)
        return pose
