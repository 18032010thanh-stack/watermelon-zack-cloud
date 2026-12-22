"""Author the subscriber shorts against the pinned Bounce engine."""
from __future__ import annotations

import argparse
import importlib
import json
import os
from pathlib import Path
import sys

FPS = 30
AUTHOR = Path(os.environ["SHORTS_AUTHOR"]).resolve()
sys.path.insert(0, str(AUTHOR / "bounce" / "core"))
sys.path.insert(0, str(AUTHOR / "bounce"))
from anim import Scene
from moves import walk

FACES = {p.stem for p in (AUTHOR / "assets/generated/faces").glob("*.png")}


def shot(name, seconds, set_name, camera, end=None):
    scene = Scene(name, seconds, set_name)
    scene.cam.key(0, **camera)
    if end:
        scene.cam.key(seconds, **end)
    scene.short_props = []
    scene.graphics = []
    scene.cues = []
    return scene


def avatar(scene, name, x, y, face="neutral", yaw=0):
    asset = {"GAX": "jax", "Rival": "dex", "Friend": "mia", "Guest": "kai"}[name]
    actor = scene.actor(name, asset, x=x, y=y, yaw=yaw)
    emotion(actor, 0, face)
    return actor


def emotion(actor, t, name):
    if name not in FACES or name == "talk":
        raise ValueError(f"Invalid non-speaking face: {name}")
    actor.face(t, name)


def keys(actor, poses):
    for time, pose in poses:
        actor.key(time, pose)


def stride(actor, t, x, y, scene, gait="walk"):
    return walk.walk(actor, t, x, y, scene=scene, gait=gait)


def mesh(scene, label, asset, span, positions, angles=None, parent=None, **options):
    scene.short_props.append(dict(name=label, asset=asset, span=span,
                                  poses=positions, angles=angles or [], parent=parent, **options))


def graphic(scene, start, end, kind, text="", detail=""):
    scene.graphics.append(dict(start=start, end=end, kind=kind, text=text, detail=detail))


def cue(scene, t, name, gain=.72):
    if "/" in name or t < 0 or t >= scene.duration:
        raise ValueError(f"Invalid sound cue {t}: {name}")
    scene.cues.append(dict(t=t, sample=name, gain=gain))


def camera(tx=0, ty=0, tz=2.7, dist=12, az=0, el=7, fov=45):
    return dict(tx=tx, ty=ty, tz=tz, dist=dist, az=az, el=el, fov=fov)


def subscriber_ending(set_name, count, pose="celebrate"):
    scene = shot("loading", 2.7, set_name, camera(tx=-2.5, dist=9, az=-8),
                 camera(tx=-2.4, dist=8.5, az=-4))
    lead = avatar(scene, "GAX", -1.45, 0, "worried")
    rival = avatar(scene, "Rival", 2.5, -.5, "neutral", 18)
    keys(lead, [(0, {"rarm.swing": 68, "head.nod": 8}),
                (1.2, {"rarm.swing": 82, "head.nod": 3}), (2.4, {"head.turn": -6})])
    keys(rival, [(0, {"head.turn": 25}), (1.4, {"torso.pitch": 6, "head.turn": 37})])
    graphic(scene, 0, 2.7, "load")
    graphic(scene, 1.04, 2.7, "cta", "SUBSCRIBE")
    cue(scene, 1.05, "ui_pop_0", .45)
    cue(scene, 1.74, "ui_confirm_2", .29)

    reveal = shot("reveal", 3.5, set_name, camera(tz=2.8, dist=12.2, az=10),
                  camera(tz=2.8, dist=10.3, az=2))
    lead = avatar(reveal, "GAX", -1.5, 0, "shock")
    rival = avatar(reveal, "Rival", 2.4, -.3, "shock", 14)
    keys(lead, [(0, {"head.nod": 10}), (.55, {"arms.swing": 107, "arms.raise": 15, "root.z": .21}),
                (1.05, {"arms.swing": 65, "root.z": 0}), (2.0, {"head.turn": -12, "rarm.swing": 85})])
    keys(rival, [(0, {"torso.pitch": -9, "arms.swing": 42}),
                 (1.1, {"head.nod": 18, "arms.swing": 12}),
                 (2.3, {"head.nod": -5, "rarm.swing": 83 if pose == "celebrate" else 48})])
    emotion(lead, .46, "joy")
    emotion(rival, 1.3, "blushing")
    graphic(reveal, 0, 3.5, "count", count, "GAX")
    cue(reveal, .08, "ui_confirm_0", .64)
    cue(reveal, 1.05, "step_wood_1", .4)
    return scene, reveal


def write_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n",
                    encoding="utf-8")


def bake_episode(request, destination):
    module = importlib.import_module(request["episode"])
    destination.mkdir(parents=True, exist_ok=True)
    offset = 0
    shots = []
    sounds = []
    for scene in module.episode():
        result = scene.bake(FPS)
        if not result["frames"] or not all(
            state["face"] in FACES and state["face"] != "talk"
            for frame in result["frames"] for state in frame["actors"].values()
        ):
            raise ValueError(f"Missing or invalid face in {scene.name}")
        result.update(short_props=scene.short_props, graphics=scene.graphics,
                      stage_dressing=request["episode"] == "ep01")
        write_json(destination / (scene.name + ".json"), result)
        count = len(result["frames"])
        camera_count = len({tuple(frame["cam"]["pos"]) for frame in result["frames"]})
        actor_count = len({json.dumps(frame["actors"], sort_keys=True) for frame in result["frames"]})
        if camera_count < 2 or actor_count < 2:
            raise ValueError(f"Frozen animation in {scene.name}")
        shots.append(dict(name=scene.name, frames=count, offset=offset,
                          camera_positions=camera_count, actor_states=actor_count))
        for sound in scene.cues:
            sounds.append(dict(sound, t=round(sound["t"] + offset / FPS, 5)))
        offset += count
    duration = offset / FPS
    if not 25 <= duration <= 45:
        raise ValueError(f"Episode outside its agreed duration: {duration}")
    write_json(destination / "manifest.json", dict(episode=request["episode"],
               fps=FPS, frames=offset, shots=shots, cues=sounds, music=module.MUSIC))


if __name__ == "__main__" and not getattr(sys.modules["__main__"], "SHORTS_LOADED", False):
    sys.modules["__main__"].SHORTS_LOADED = True
    sys.modules["scenes"] = sys.modules[__name__]
    parser = argparse.ArgumentParser()
    parser.add_argument("request", type=Path)
    parser.add_argument("destination", type=Path)
    arguments = parser.parse_args()
    bake_episode(json.loads(arguments.request.read_text()), arguments.destination)
