"""Kay V5: recompose already verified EP01 Blender renders. Never use reference footage."""
import argparse,hashlib,json,subprocess,time
from pathlib import Path
import cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
cv2.setNumThreads(1)
W,H=1080,1920
B=[244,665,1084,1500,1920]; HEADER=205; BOTTOM=200; GAP=2
OLD=np.diff(B); HEIGHTS=np.diff(np.rint(np.r_[0,np.cumsum(OLD)]*(H-HEADER-BOTTOM-3*GAP)/sum(OLD)).astype(int))
RANK_START=[None,1606,1657,1864]; INSANITY_START=1790
COLORS=['#FFFFFF','#DA1452','#3F7FE9','#F6C93A']; NAMES=['MADNESS','OBSESSION','DISCIPLINE','MOTIVATION']; MAXX=[222,247,244,272]
HEADER_SHA='a664c3f384f9c1bb6277066a06fc12b40adf5f7ccdb42a75665e44c83e30cb05'
FONT='/usr/share/fonts/truetype/lato/Lato-Black.ttf'; HEAVY='/usr/share/fonts/truetype/lato/Lato-Heavy.ttf'
K3=np.ones((3,3),np.uint8); K5=np.ones((5,5),np.uint8); K7=np.ones((7,7),np.uint8)
def sha(p):
    with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def lime(a):
    r,g,b=a.astype(np.int16).transpose(2,0,1);return (g-r>=5)&(g-b>=13)&(r-b>=3)&(g>=34)
def remove_mascot(frame):
    roi=frame[180:303,810:1080].copy();lo=roi.min(2);hi=roi.max(2)
    strokes=((lo>69)&((hi.astype(np.int16)-lo)<42)).astype(np.uint8)
    strokes=cv2.morphologyEx(strokes,cv2.MORPH_CLOSE,K3)
    _,cc,stats,_=cv2.connectedComponentsWithStats(strokes,8)
    ids=np.unique(cc[58:64]);ids=ids[ids>0]
    keep=np.zeros_like(strokes)
    for k in ids:
        if stats[k,cv2.CC_STAT_AREA]>=7 and stats[k,cv2.CC_STAT_TOP]<64 and stats[k,cv2.CC_STAT_TOP]+stats[k,cv2.CC_STAT_HEIGHT]>64:keep[cc==k]=255
    keep=cv2.dilate(keep,K5,iterations=1)
    contours,_=cv2.findContours(keep,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE);cv2.drawContours(keep,contours,-1,255,-1)
    keep[:64]=0
    if keep.any():frame[244:303,810:1080]=cv2.inpaint(roi[64:],keep[64:],4,cv2.INPAINT_TELEA)
def clean_label(a,i,n):
    roi=a[:51,:420];r,g,b=roi.astype(np.int16).transpose(2,0,1)
    m=[(g-r>=5)&(g-b>=13)&(r-b>=3)&(g>=34),(r-g>35)&(r-b>18)&(r>65),(b-r>35)&(b-g>22)&(b>65),(r-b>35)&(g-b>35)&(r>65)][i]
    mx=MAXX[i];m[:,mx:]=False;m[:10]=False;m[47:]=False
    if i and n>=RANK_START[i]-4:
        yy,xx=np.indices(m.shape);v=roi.astype(np.int16)
        m|=(xx>=mx-3)&(xx<mx+92)&(yy>=12)&(yy<=44)&(v.min(2)>85)&(np.ptp(v,axis=2)<70)
    if m.any():a[:51,:420]=cv2.inpaint(roi,cv2.dilate(m.astype(np.uint8)*255,K7),4,cv2.INPAINT_TELEA)
def whiten(a):
    v=a.astype(np.int16);r,g,b=v.transpose(2,0,1);m=lime(a);halo=cv2.dilate(m.astype(np.uint8),K3)>0
    m|=halo&(g>=r+1)&(g>=b+4)&(r>=b-8);a[m]=g[m,None]
    return int(m.sum())
def label(i,ins,rank):
    name='INSANITY' if i==0 and ins else NAMES[i];f=ImageFont.truetype(FONT,42);fr=ImageFont.truetype(HEAVY,28)
    im=Image.new('RGBA',(500,48));d=ImageDraw.Draw(im)
    width=int(d.textlength(name,font=f))+60+(85 if rank else 0)
    aa=np.arange(500);ay=np.arange(48);alpha=(np.clip((width+30-aa)/30,0,1)[None,:]*np.clip((48-ay)/8,0,1)[:,None]*205).astype(np.uint8)
    a=np.zeros((48,500,4),np.uint8);a[:,:,:3]=[9,10,13];a[:,:,3]=alpha;im=Image.fromarray(a);d=ImageDraw.Draw(im)
    c=COLORS[i];d.ellipse((20,19,32,31),fill=c)
    d.text((44,5),name,font=f,anchor='lt',fill='#08090C' if i==0 and ins else c,stroke_width=2 if i==0 and ins else 1,stroke_fill='#FFFFFF' if i==0 and ins else '#09090A')
    if rank:d.text((44+round(d.textlength(name,font=f))+14,14),'\u00b7 '+rank,font=fr,anchor='lt',fill='#FFFFFF',stroke_width=1,stroke_fill='#09090A')
    return np.asarray(im)
class Restyler:
    def __init__(self,header):
        assert sha(header)==HEADER_SHA,'Wrong selected V5 header'
        self.header=np.array(Image.open(header).convert('RGB'));assert self.header.shape==(HEADER,W,3)
        self.labels={(i,ins,rank):label(i,ins,rank) for i in range(4) for ins in [False,True] for rank in ['', ['','1ST','2ND','3RD'][i]]}
    def frame(self,frame,n):
        a=frame.copy();remove_mascot(a);out=np.empty((H,W,3),np.uint8);out[:]=[9,10,13];out[:HEADER]=self.header;y=HEADER;count=0
        for i,h in enumerate(HEIGHTS):
            h=int(h);src=a[B[i]:B[i+1]];clean_label(src,i,n)
            if i==0:count=whiten(src)
            w=round(W*h/OLD[i]);x=(W-w)//2
            layer=cv2.resize(src,(w,h),interpolation=cv2.INTER_LANCZOS4);out[y:y+h,x:x+w]=layer
            rank=['','1ST','2ND','3RD'][i] if i and n>=RANK_START[i] else ''
            lab=self.labels[(i,n>=INSANITY_START,rank)];roi=out[y:y+48,x:x+500];alpha=lab[:,:,3,None].astype(np.uint16)
            roi[:]=((roi.astype(np.uint16)*(255-alpha)+lab[:,:,:3].astype(np.uint16)*alpha+127)//255).astype(np.uint8)
            y+=h+GAP
        assert y-GAP==H-BOTTOM
        return out,count
def read_exact(stream,n):
    b=stream.read(n)
    if not b:return None
    while len(b)<n:
        part=stream.read(n-len(b))
        if not part:raise EOFError('Truncated RGB frame')
        b+=part
    return b
def run(args):
    src=Path(args.input);out=Path(args.output);out.parent.mkdir(parents=True,exist_ok=True);restyle=Restyler(args.header);t0=time.monotonic()
    dec=subprocess.Popen(['ffmpeg','-nostdin','-v','error','-threads','4','-i',str(src),'-map','0:v:0','-an','-pix_fmt','rgb24','-f','rawvideo','-threads','1','-'],stdout=subprocess.PIPE)
    enc=subprocess.Popen(['ffmpeg','-nostdin','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920','-r','60','-i','-','-an','-vf','scale=iw:ih:out_color_matrix=bt709:out_range=tv:flags=lanczos+accurate_rnd,format=yuv420p','-c:v','libx264','-preset','fast','-crf','12','-threads','4','-g','120','-keyint_min','120','-sc_threshold','0','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-color_range','tv','-movflags','+faststart',str(out)],stdin=subprocess.PIPE)
    count=0;greens=0;qa=out.parent/('qa_'+str(args.start));qa.mkdir(exist_ok=True);samples={0,60,540,780,1500,1606,1657,1790,1860,1864,2100,2220,2460,2507,args.start,args.start+args.frames-1}
    try:
        while True:
            b=read_exact(dec.stdout,W*H*3)
            if b is None:break
            n=args.start+count;im,g=restyle.frame(np.frombuffer(b,np.uint8).reshape(H,W,3),n);greens+=g
            if n in samples:Image.fromarray(im).save(qa/f'{n:06d}.png',compress_level=2)
            enc.stdin.write(im.tobytes());count+=1
            if count%120==0:print('FRAMES',args.start,count,round(time.monotonic()-t0,1),flush=True)
        enc.stdin.close();assert dec.wait()==0;assert enc.wait()==0
    except BaseException:
        dec.kill();enc.kill();raise
    assert count==args.frames,(count,args.frames)
    data={'input':src.name,'input_sha256':sha(src),'header_sha256':HEADER_SHA,'first':args.start,'last':args.start+count-1,'frames':count,'output_sha256':sha(out),'output_bytes':out.stat().st_size,'width':W,'height':H,'fps':60,'lane_heights':[int(v) for v in HEIGHTS],'layout':{'header':HEADER,'bottom':BOTTOM,'gap':GAP},'recolored_pixels':greens,'method':'Restyle of existing Blender-rendered frames; no reference video or new pose generation','seconds':round(time.monotonic()-t0,3)}
    out.with_suffix('.json').write_text(json.dumps(data,indent=2));print(json.dumps(data),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--input',required=True);p.add_argument('--header',required=True);p.add_argument('--output',required=True);p.add_argument('--start',type=int,default=0);p.add_argument('--frames',type=int,default=2508);run(p.parse_args())
