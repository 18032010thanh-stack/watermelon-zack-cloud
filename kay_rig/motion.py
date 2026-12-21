"""Editable control trajectories for the Kay 2.5D rigs. Metres and seconds."""

from copy import deepcopy
from dataclasses import dataclass
from itertools import accumulate
from math import cos, hypot, pi, sin, sqrt

FPS = 60
FRAMES = 264
FEET = ("near", "far")


def unit(value):
    return min(1.0, max(0.0, value))


def ease(value):
    x = unit(value)
    return x * x * (3 - 2 * x)


def ramp(time, start, end):
    return ease((time - start) / (end - start))


def pulse(time, start, peak, end):
    return ramp(time, start, peak) * (1 - ramp(time, peak, end))


@dataclass(frozen=True)
class Step:
    side: str
    lift: float
    land: float
    height: float


def phase_steps(phase, first):
    start, end = phase["start"], phase["end"]
    beats = phase["beats"]
    boundaries = [
        start + (end - start) * fraction / sum(beats)
        for fraction in accumulate(beats, initial=0)
    ]
    for index, (left, right) in enumerate(zip(boundaries, boundaries[1:])):
        land = left + (right - left) * 0.82
        height = phase["lift"] * (0.70 if index in (0, len(beats) - 1) else 1.0)
        yield Step(FEET[(index + first) % 2], left, land, height)


class Motion:
    def __init__(self, profile, speed=1.0, stride=1.0, amplitude=1.0, mode="demo"):
        if not (0.65 <= speed <= 1.5 and 0.65 <= stride <= 1.15 and 0.5 <= amplitude <= 1.2):
            raise ValueError("Supported ranges: speed .65–1.5, stride .65–1.15, amplitude .5–1.2")
        if mode not in ("demo", "advance", "retreat", "idle"):
            raise ValueError(f"Unknown motion: {mode}")
        self.profile = deepcopy(profile)
        self.speed, self.stride, self.amplitude = speed, stride, amplitude
        self.advance = self.profile["advance"]
        self.retreat = self.profile["retreat"]
        self.push = self.profile.get("push") if mode == "demo" else None
        if mode in ("advance", "idle"):
            self.retreat = None
        if mode in ("retreat", "idle"):
            self.advance = None
        if mode == "retreat":
            retreat = self.retreat
            retreat["end"] -= retreat["start"] - 0.34
            retreat["start"] = 0.34
        self.steps = list(phase_steps(self.advance, 0)) if self.advance else []
        if self.retreat:
            self.steps.extend(phase_steps(self.retreat, len(self.steps) % 2))
        self.arm_keys = [(0.0, 0.0)]
        for step in self.steps:
            if step.lift > self.arm_keys[-1][0] + 0.34:
                self.arm_keys.append((step.lift - 0.10, 0.0))
            side = 1 if step.side == "near" else -1
            self.arm_keys.append(((step.lift + step.land) / 2, side))
        if self.steps:
            self.arm_keys.append((self.steps[-1].land + 0.15, 0.0))
        self.foot_steps = {}
        for side in FEET:
            steps = [step for step in self.steps if step.side == side]
            destinations = []
            for index, step in enumerate(steps):
                next_lift = steps[index + 1].lift if index + 1 < len(steps) else step.land + 0.30
                rest_offset = self.profile["stance"][FEET.index(side)]
                before_short_pause = min(next_lift, step.land + 0.46)
                x = self.root((step.land + before_short_pause) / 2) + rest_offset
                destinations.append((step, x))
            self.foot_steps[side] = destinations

    def root(self, time):
        dx = 0.0
        if self.advance:
            p = self.advance
            dx += p["distance"] * ramp(time, p["start"], p["end"])
        if self.retreat:
            p = self.retreat
            dx -= p["distance"] * ramp(time, p["start"], p["end"])
        return self.stride * dx

    def phase(self, time):
        for name, phase in (("advance", self.advance), ("retreat", self.retreat)):
            if phase and phase["start"] <= time <= phase["end"]:
                return name, phase
        return "hold", None

    def foot(self, side, time):
        x = self.profile["stance"][FEET.index(side)]
        for step, landing in self.foot_steps[side]:
            if time < step.lift:
                break
            if time < step.land:
                progress = (time - step.lift) / (step.land - step.lift)
                height = self.amplitude * step.height * sin(pi * progress) ** 2
                return x + (landing - x) * ease(progress), height, False
            x = landing
        return x, 0.0, True

    def prop(self, time):
        push = self.push
        start_x = self.root(self.advance["end"]) + 0.40
        progress = unit((time - push["contact"]) / (push["release"] - push["contact"]))
        coast = unit((time - push["release"]) / push["glide"])
        # Constant acceleration while driven, followed by a friction-limited glide.
        release_speed = 2 * push["travel"] / (push["release"] - push["contact"])
        coast_distance = release_speed * push["glide"] / 2
        return start_x + push["travel"] * progress ** 2 + coast_distance * (2 * coast - coast ** 2)

    def arms(self, time):
        for (start, first), (end, last) in zip(self.arm_keys, self.arm_keys[1:]):
            if start <= time <= end:
                return first + (last - first) * ramp(time, start, end)
        return 0.0

    def sample(self, seconds):
        t = seconds * self.speed
        profile = self.profile
        root_x = self.root(t)
        state, _ = self.phase(t)
        weights = [
            ramp(t, phase["start"] - 0.10, phase["start"] + 0.26)
            * (1 - ramp(t, phase["end"] - 0.25, phase["end"] + 0.16))
            if phase else 0.0
            for phase in (self.advance, self.retreat)
        ]
        effort = sum(weights)
        direction_lean = sum(
            phase["lean"] * weight for phase, weight in zip((self.advance, self.retreat), weights) if phase
        )
        arm_swing = sum(
            phase["swing"] * weight for phase, weight in zip((self.advance, self.retreat), weights) if phase
        ) * self.amplitude
        arm_wave = -self.arms(t)
        intro = (self.advance or self.retreat or {"start": 0.15})["start"]
        anticipate = pulse(t, 0.0, intro * 0.88, intro + 0.15)
        brake = sum(
            pulse(t, segment["end"] - 0.22, segment["end"] + 0.005, segment["end"] + 0.22)
            for segment in (self.advance, self.retreat) if segment
        )
        accent = self.profile.get("accent") if self.advance else None
        accent_weight = pulse(t, *accent["time"]) if accent else 0.0
        hip = profile["hip"] + profile["idle_rise"] * (1-effort) + self.amplitude * (
            -profile["anticipation"] * anticipate - 0.07 * brake
            - profile["bounce"] * abs(arm_wave) * effort + 0.010 * sin(2 * pi * t * 1.25)
        )
        lean = direction_lean + 10.0 * anticipate + 9.0 * brake
        if accent:
            hip -= self.amplitude * accent["drop"] * accent_weight
            lean += accent["lean"] * accent_weight
        push_weight = 0.0
        contact = False
        prop_x = None
        if self.push:
            push = self.push
            contact = push["contact"] <= t <= push["release"]
            push_weight = ramp(t, push["contact"] - 0.19, push["contact"]) * (
                1 - ramp(t, push["release"], push["release"] + 0.19)
            )
            prop_x = self.prop(t)
            lean += 13 * push_weight
        feet = {side: self.foot(side, t) for side in FEET}
        reach = sum(profile["leg"]) - 0.010
        for x, height, _ in feet.values():
            hip = min(hip, height + profile["stroke"]/2 + sqrt(max(0, reach**2 - (x-root_x)**2)))
        lean *= self.amplitude
        angle = lean * pi / 180
        shoulder = (root_x + profile["torso"] * sin(angle), hip + profile["torso"] * cos(angle))
        hands = {}
        for sign, side in ((1, "near"), (-1, "far")):
            idle_x, idle_y = profile["hands"]["hold"][FEET.index(side)]
            advance_x, advance_y = profile["hands"]["advance"]
            retreat_x, retreat_y = profile["hands"]["retreat"]
            dx = idle_x * (1-effort) + advance_x*weights[0] + retreat_x*weights[1]
            dy = idle_y * (1-effort) + advance_y*weights[0] + retreat_y*weights[1]
            dx += sign * arm_wave * arm_swing
            dy += 0.10 * max(0, sign * arm_wave) * effort
            x, y = shoulder[0] + dx, shoulder[1] + dy
            if side == "near" and self.push:
                surface = prop_x - profile["stroke"] / 2
                x += (surface - x) * push_weight
                y += (self.push["wrist_y"] - y) * push_weight
            dx, dy = x-shoulder[0], y-shoulder[1]
            reach_fraction = min(1.0, (sum(profile["arm"])-0.012)/max(hypot(dx, dy), 0.001))
            hands[side] = (shoulder[0] + dx*reach_fraction, shoulder[1] + dy*reach_fraction)
        return {
            "root": root_x, "hip": hip, "lean": lean, "head_tilt": 0.24 * lean - 5 * brake,
            "feet": feet, "hands": hands,
            "prop": prop_x, "grip": contact, "state": state,
        }
