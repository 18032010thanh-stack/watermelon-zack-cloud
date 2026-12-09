"""Generate story-neutral set bakes for the unmodified author renderer."""
import json
from pathlib import Path
import shutil
import sys

engine, out, room_source = map(Path, sys.argv[1:])
sys.path.insert(0, str(engine / "bounce" / "core"))
from anim import Scene

out.mkdir(parents=True, exist_ok=True)
render_dir = engine / "bounce" / "render"
shutil.copyfile(room_source, render_dir / "rc2_rooms.py")

for room, cx, cy in (
    ("bedroom", -2.8, -2.8), ("study", -2.0, -3.5), ("kitchen", -1.8, -4.25),
    ("dining", -2.3, -2.8), ("living", -2.0, -2.9),
):
    setname = f"rc2_{room}"
    (render_dir / "setlib" / f"{setname}.py").write_text(
        f"from rc2_rooms import demo\n\ndef build(rng, lk):\n    demo(rng, lk, {room!r})\n", encoding="utf-8")
    s = Scene(setname, duration=1/24, set_name=setname)
    s.look = "interior"
    s.cam.key(0, tx=cx, ty=cy, tz=2.15, dist=10.45, az=-22, el=28, fov=69)
    (out / f"{room}.json").write_text(json.dumps(s.bake(24)), encoding="utf-8")


for creature, look, y, height in (("gatekeeper", "night", -2.5, 3.1), ("cootie", "day", -2.5, 1.35)):
    name = "creature_" + creature
    s = Scene(name, duration=1/24, set_name="rc2_living")
    s.look = look
    s.cam.key(0, tx=1.8, ty=y, tz=height, dist=9.8, az=-15, el=17, fov=60)
    s.props.append(dict(kind="turkey", style=creature, pos=(1.65, y, 0), yaw=90))
    (out / f"{name}.json").write_text(json.dumps(s.bake(24)), encoding="utf-8")
