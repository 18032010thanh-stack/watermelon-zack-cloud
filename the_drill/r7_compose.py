"""Stitch four actual Blender orthographic camera passes into the Kay V5 canvas."""
import pathlib,json,argparse,hashlib
from PIL import Image
P=pathlib.Path
HEIGHTS=[379,377,375,378];BODY=[h-48 for h in HEIGHTS]
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--render',required=True);ap.add_argument('--motion',required=True);ap.add_argument('--out',required=True);a=ap.parse_args()
    root=P(a.render);out=P(a.out);out.mkdir(parents=True,exist_ok=True)
    tracks=json.loads(P(a.motion).read_text());rec=json.loads((root/'render_receipt.json').read_text())
    assert rec['no_images'] and rec['lanes']==[0,1,2,3]
    normal=Image.open(root/'ui_normal.png').convert('RGB');state=Image.open(root/'ui_states.png').convert('RGB')
    assert normal.size==state.size==(1080,1920)
    hashes={}
    for n in rec['frames']:
        canvas=normal.copy();top=205
        for i,h in enumerate(HEIGHTS):
            f=root/f'lane_{i}'/f'f_{n:04d}.png';im=Image.open(f).convert('RGB')
            if rec['mode']=='full':assert im.size==(972,BODY[i]),(f,im.size)
            if im.size!=(972,BODY[i]):im=im.resize((972,BODY[i]),Image.Resampling.LANCZOS)
            canvas.paste(im,(54,top+48))
            if (i==0 and n>=1782) or tracks[i][n]['finished']:
                canvas.paste(state.crop((54,top,1026,top+48)),(54,top))
            top+=h+2
        f=out/f'f_{n:04d}.png';canvas.save(f,compress_level=2);hashes[str(n)]=hashlib.sha256(f.read_bytes()).hexdigest()
    (out.parent/'composition_receipt.json').write_text(json.dumps({'frames':rec['frames'],'mode':rec['mode'],'sha256':hashes,'no_images':rec['no_images'],'commit':rec['commit'],'max_bone_error':max(x['bone_projection_error'] for x in rec['records']),'max_camera_error':max(x['camera_projection_error_px'] for x in rec['records'])},indent=2))
if __name__=='__main__':main()
