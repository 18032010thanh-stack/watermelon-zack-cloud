"""Install only BO prop hooks into the pinned author's runtime checkout.
No source files or assets are redistributed. Invoke once after checkout.
Fail on unexpected anchors; keep original engine behavior for native props.
"""
import pathlib,sys

HERE=pathlib.Path(__file__).resolve().parent
def patch(path,anchor,replacement):
    s=path.read_text(encoding="utf-8")
    if replacement in s:return
    if s.count(anchor)!=1:raise ValueError("unexpected author source anchor: "+str(path))
    path.write_text(s.replace(anchor,replacement,1),encoding="utf-8")
def install(engine):
    planner=engine/"bounce/tools/plan_story.py"
    renderer=engine/"bounce/render/blender_render.py"
    a="import propinfo  # noqa: E402"
    patch(planner,a,a+"\n# BO candidate prop metadata, no Blender dependency\nsys.path.insert(0, "+repr(str(HERE))+")\nfrom prop_metadata import register as _bo_metadata\n_bo_metadata()")
    a="bpy.ops.wm.read_factory_settings(use_empty=True)"
    patch(renderer,a,a+"\n# BO candidate prop library, reuse normal renderer\nsys.path.insert(0, os.path.join(BOUNCE, 'core'))\nsys.path.insert(0, "+repr(str(HERE))+")\nimport small_props as _bo_small\nimport large_props as _bo_large\n_bo_small.register()\n_bo_large.register()")
    # The user approved removing Bo's original red bear beanie only.
    a='    rig = rbx_import.import_avatar(adir, name)'
    patch(renderer,a,a+'\n    if avatar == "red" and name.casefold() == "bo":\n        _bo_small.remove_bo_beanie(rig, name)')
    # Standalone light props get explicit state events; native props untouched.
    a='    bsets.prop(p, data["fps"])'
    patch(renderer,a,'    _bo_root = bsets.prop(p, data["fps"])\n    if p.get("prop") in ("bo_flashlight", "bo_headlamp", "bo_four_lamp_hat") and "light_keys" in p:\n        from runtime_lights import apply_light_keys\n        apply_light_keys(_bo_root, p["light_keys"], data["fps"])')
    a='            if pr.get("path"):          # moving prop: [[t, x, y, yaw(, z, pitch, scale)], ...], t = seconds or "wN"'
    patch(planner,a,'            if "light_keys" in pr:\n                lp["light_keys"] = [[at(k[0]), k[1]] for k in pr["light_keys"]]\n'+a)

    # Explicit attachment events use the author's existing beat-relative at().
    # Caller supplies shot-measured loc/rot/scale; do not auto-fit.
    a='    return S\n\n\ndef _blocked'
    patch(planner,a,'    S.bo_lit_attachments = [dict(q, start=at(q["start"]), end=at(q["end"]), light_keys=[[at(k[0]), k[1]] for k in q["light_keys"]]) for q in b.get("bo_lit_attachments", [])]\n'+a)
    core=engine/"bounce/core/anim.py"
    a='        extra = {"look": self.look} if self.look else {}'
    patch(core,a,a+'\n        if getattr(self, "bo_lit_attachments", None): extra["bo_lit_attachments"] = self.bo_lit_attachments')
    a='for aname, rig in rigs.items():\n    if any("girth"'
    patch(renderer,a,'from lit_attachments import attach_lit_props\nlist(attach_lit_props(data, rigs, HELD))\n\n'+a)

if __name__=="__main__":
    install(pathlib.Path(sys.argv[1]).resolve())
