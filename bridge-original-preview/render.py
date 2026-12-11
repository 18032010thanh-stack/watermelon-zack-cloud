"""Render one of four approval stills. No full-video execution path exists."""
import argparse,hashlib,json,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from scene import build_scene

def main():
    args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:]
    ap=argparse.ArgumentParser();ap.add_argument('--scene',type=int,required=True,choices=range(4));ap.add_argument('--output',type=Path,required=True)
    ap.add_argument('--samples',type=int,default=32,choices=[32]);ap.add_argument('--seed',type=int,default=20261211,choices=[20261211])
    ap.add_argument('--debug-raster',action='store_true');ns=ap.parse_args(args)
    ns.output.mkdir(parents=True,exist_ok=True);path=ns.output/f'scene_{ns.scene:02d}.png'
    if path.exists():raise ValueError('Refuse to overwrite a previous preview image')
    start=time.monotonic();canvas,anchors=build_scene(ns.scene)
    if ns.debug_raster:
        from canvas import raster_debug
        raster_debug(canvas,path,width=1080,supersample=1)
        version=None;engine='PIL_AUTHORING_ONLY'
    else:
        from renderer import BlenderCanvas
        renderer=BlenderCanvas(1080,1920,ns.samples,threads=4);renderer.base_seed=ns.seed
        renderer.render(canvas,path,ns.scene);version=renderer.bpy.app.version_string;engine='CYCLES'
    manifest={'task_id':'bridge-original-preview-20261211','stage':'preview_stills','scene_id':ns.scene,'width':1080,'height':1920,
              'samples':ns.samples,'seed':ns.seed,'cycles_seed':ns.seed+ns.scene,'blender_version':version,'engine':engine,
              'file':path.name,'bytes':path.stat().st_size,'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),
              'seconds':round(time.monotonic()-start,4),'primitive_count':len(canvas.commands),'anchors':anchors,
              'allow_full':False,'visual_approval':'NOT_ASSERTED','full_render_authorization':'REQUIRES_USER_APPROVAL_AFTER_PREVIEW'}
    (ns.output/'render_manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(manifest,ensure_ascii=False),flush=True)

if __name__=='__main__':main()
