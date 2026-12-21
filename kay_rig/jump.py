"""Planar takeoff, ballistic flight, compression and recovery in scene units."""
from math import pi, sin, cos, sqrt

from motion import FEET, FPS, pulse, unit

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
