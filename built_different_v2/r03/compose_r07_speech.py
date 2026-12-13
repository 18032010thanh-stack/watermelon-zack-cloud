"""Apply rendered Blender RGBA speech layers, with R07-style fade and soft halo.
No font rasterizer or graphics synthesis outside Blender. Only compositing,
alpha scaling and a blur of the already-rendered transparent text."""
import argparse,json,hashlib,math,pathlib
from PIL import Image,ImageFilter
def smooth(x):
    x=max(0.,min(1.,x));return x*x*(3-2*x)
class Layer:
    def __init__(self,spec,assets):
        self.path=pathlib.Path(spec);self.s=json.loads(self.path.read_text());self.style=self.s["style"]
        self.assets=pathlib.Path(assets);r=json.loads((self.assets/"speech_receipt.json").read_text())
        assert r["no_image_textures"] and r["engine"]=="CYCLES"
        assert r["spec_sha256"]==hashlib.sha256(self.path.read_bytes()).hexdigest()
        assert r["font_sha256"]==self.s["font"]["sha256"]
        self.images={};self.halos={}
        for rec in r["records"]:
            p=self.assets/rec["file"];assert hashlib.sha256(p.read_bytes()).hexdigest()==rec["sha256"]
            key=(rec["cue"],rec["visible_characters"])
            im=Image.open(p).convert("RGBA");assert im.size==(r["width"],r["height"])
            self.images[key]=im
            # Blur the native rendered alpha; use soft premultiplied color to avoid a black outline.
            halo=im.convert("RGBa").filter(ImageFilter.GaussianBlur(self.style["halo_blur_px"])).convert("RGBA")
            self.halos[key]=halo
    def cue(self,frame):return next((c for c in self.s["cues"] if c["start"]<=frame<c["end"]),None)
    def apply(self,im,frame):
        c=self.cue(frame)
        if c is None:return im
        elapsed=frame-c["start"]+1;remain=c["end"]-frame
        a=min(smooth(elapsed/(self.style["fade_in_seconds"]*30)),smooth(remain/(self.style["fade_out_seconds"]*30)))
        k=(c["id"],min(len(c["text"]),math.ceil(len(c["text"])*min(1.,elapsed/(self.style["reveal_seconds"]*30)))))
        assert k in self.images
        core=self.images[k];halo=self.halos[k]
        if im.size!=(self.s["width"],self.s["height"]):
            sx=im.width/self.s["width"];sy=im.height/self.s["height"];assert abs(sx-sy)<.001
            wh=(round(core.width*sx),round(core.height*sy))
            core=core.resize(wh,Image.Resampling.LANCZOS);halo=halo.resize(wh,Image.Resampling.LANCZOS)
        dest=(round(c["center"][0]*im.width-core.width/2),round(c["center"][1]*im.height-core.height/2))
        assert 0<=dest[0] and 0<=dest[1] and dest[0]+core.width<=im.width and dest[1]+core.height<=im.height
        im=im.convert("RGBA")
        for src,alpha in ((halo,a*self.style["halo_opacity"]),(core,a)):
            lay=src.copy();lay.putalpha(lay.getchannel("A").point([round(i*alpha) for i in range(256)]));im.alpha_composite(lay,dest)
        return im.convert("RGB")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--spec",required=True);p.add_argument("--assets",required=True);p.add_argument("--input",required=True);p.add_argument("--frame",type=int,required=True);p.add_argument("--out",required=True);a=p.parse_args()
    Layer(a.spec,a.assets).apply(Image.open(a.input).convert("RGB"),a.frame).save(a.out)
