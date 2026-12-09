"""Register write receipt + telemetry, then execute the unchanged B09 adapter."""
import os, sys, time, json, runpy, pathlib, hashlib, resource
import bpy, gpu
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
from pipeline import write, png_valid, digest
assert os.environ.get('GITHUB_ACTIONS')=='true'
args=sys.argv[sys.argv.index('--')+1:]
out=pathlib.Path(args[0]);lo,hi=map(int,args[1:]);out.mkdir(parents=True,exist_ok=True)
k=os.environ['B09_RENDER_KEY'];files={};started=time.monotonic();last=started
def read_platform():
    platform={}
    for name in ('backend_type_get','device_type_get','vendor_get','renderer_get','version_get'):
        try:platform[name]=str(getattr(gpu.platform,name)())
        except Exception as e:platform[name]='unavailable:'+type(e).__name__
    platform.update(blender=bpy.app.version_string,lp_threads=os.getenv('LP_NUM_THREADS','default'),image_os=os.getenv('ImageOS'),image_version=os.getenv('ImageVersion'),cpu_count=os.cpu_count())
    return platform
platform=read_platform()
print('GPU_PLATFORM_INITIAL',json.dumps(platform),flush=True)

def checkpoint(scene,*_):
    global last,platform
    f=scene.frame_current
    if not lo<=f<=hi:return
    p=out/'frames'/f'{f:04d}.png'
    if not png_valid(p):return
    files[p.name]=digest(p);now=time.monotonic();actual=read_platform()
    if not any(str(actual[x]).startswith('unavailable:') for x in ('backend_type_get','device_type_get','renderer_get','version_get')):platform=actual
    write(out/'checkpoint.json',{'render_key':k,'files':files,'platform':platform});print('FRAME_METRIC',json.dumps({'frame':f,'seconds_since_previous':round(now-last,3),'max_rss_kb':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}),flush=True);last=now
bpy.app.handlers.render_write.append(checkpoint)
# Run with the same sys.argv and full bake. Do not change original adapter or renderer.
runpy.run_path('rc1-native-pilot/ep02_b09_selected_motion.py',run_name='__main__')
# If render_write was unavailable for a frame, accept only completed, validated original receipt.
r=json.loads((out/'RUNTIME_RECEIPT.json').read_text());assert r['status']=='TECHNICAL_RENDER_COMPLETE'
for name,h in r['files'].items():
    p=out/'frames'/name;assert png_valid(p) and digest(p)==h;files[name]=h
platform=read_platform();print('GPU_PLATFORM_FINAL',json.dumps(platform),flush=True);write(out/'platform.json',platform)
write(out/'checkpoint.json',{'render_key':k,'files':files,'platform':platform})
