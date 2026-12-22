"""Run immutable R01 renderer, selecting the new Master callback instead of a story-only adapter."""
import os,sys
from pathlib import Path
project=Path(os.environ['MASTER_R01_ROOT']).resolve();source=project/'scene/render_r01.py'
root=Path(__file__).resolve().parent;sys.path.insert(0,str(root))
text=source.read_text(encoding='utf-8');anchor='SET_MODULE_NAME = "full_sets" if ARGS.proof == "story" else "r01_sets"'
if text.count(anchor)!=1:raise RuntimeError('Pinned renderer changed: cannot apply master bridge')
text=text.replace(anchor,'SET_MODULE_NAME = "master_adapter" if ARGS.proof == "story" else "r01_sets"')
text=text.replace('sha256(SCENE_DIR / f"{SET_MODULE_NAME}.py")','sha256(Path(r01_sets.__file__))')
# Explicit local-only fallback: actual Blender CPU render for inspection when EGL is unavailable.
if os.environ.get('MASTER_DIAGNOSTIC_ENGINE')=='cycles':
 key='profile_receipt = apply_render_profile(scene)'
 if text.count(key)!=1:raise RuntimeError('Renderer callback anchor changed')
 text=text.replace(key,key+"\n    scene.render.engine = 'CYCLES'\n    scene.cycles.device = 'CPU'\n    scene.cycles.samples = max(2, min(32, ARGS.samples))\n    scene.cycles.use_denoising = False\n    profile_receipt['diagnostic_engine'] = 'CYCLES_CPU'\n    scene.render.use_compositing = False")
exec(compile(text,str(source),'exec'),{'__name__':'__main__','__file__':str(source)})
