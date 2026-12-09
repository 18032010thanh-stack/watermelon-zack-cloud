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
    s.cam.key(0, tx=cx, ty=cy, tz=2.15, dist=8.8, az=-28, el=27, fov=62)
    (out / f"{room}.json").write_text(json.dumps(s.bake(24)), encoding="utf-8")

for look in ("day", "night"):
    name = f"door_{look}"
    s = Scene(name, duration=1.0 if look == "night" else 1/24, set_name="rc2_living")
    s.look = look
    s.cam.key(0, tx=3.75, ty=7.25, tz=2.6, dist=7.6, az=8, el=10, fov=56)
    paths = [[0.0, 1.47, 7.34, 0], [0.2, 1.47, 7.34, 0],
             [0.8, 1.47, 7.34, -86], [1.0, 1.47, 7.34, -86]]
    s.props.append(dict(kind="lib", prop="door_leaf", pos=(1.47, 7.34, 0), scale=1.19,
                        path=paths if look == "night" else []))
    (out / f"{name}.json").write_text(json.dumps(s.bake(24)), encoding="utf-8")
