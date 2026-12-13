#!/usr/bin/env python3
"""Exact-reference production using the approved EP01 QMS2/Blender pipeline.
No source movie or source texture enters Blender. The frame cache is ephemeral.
The uploaded reference is the ground truth; any publicly obtainable encoding
must pass identity checks first. Render outputs are sealed for private delivery.
"""
import argparse, base64, hashlib, io, json, math, os, re, shutil, subprocess, sys, time, zipfile
from pathlib import Path
import numpy as np
from PIL import Image
from cryptography.hazmat.primitives import hashes,serialization
from cryptography.hazmat.primitives.asymmetric import padding
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT=Path(__file__).resolve().parents[1]
W,H,FPS,N=1440,2560,30,1104
SOURCE_ID="AYezsLmT9Js"
LOCAL_SHA="6cdea7175722e512f52bf45b5fb2d370a27ef9482c0f9d76b9b8969ab2a3a384"
SAMPLE=[0,30,90,167,280,350,440,520,650,700,780,870,970,1103]
FINGERPRINT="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"
PUBLIC=b"""-----BEGIN PUBLIC KEY-----
MIIBojANBgkqhkiG9w0BAQEFAAOCAY8AMIIBigKCAYEAwqrW756F53ULJGhpNswW
VfE/cUqboDNp6twlraepdGg5bgv71UDNJcOgLm9p8UFY7AWwWxT3E6D4MTtC6eH7
sz0QOYTVV9ByepESPcisKf3zk4SLcm6a2WNJnr4DyfyLoG+r94gLWmM1RZXeEtcg
aFgVOjfzqBlVdBkYb90HBEYRDCyhMOpoBY+KA2UsLl+TaoIVYInXyXsaJOQ5e+fA
zwazlsBFEzihd+zpsZ5okFY1TlgjCgQwWpSacJ5K/UtzzVxQv61v3kJVSumWJK+J
gO3mFkqx/Vngd+y9MuNDHnoLHIDmNPDkISj2iuV3Vj6iFGwQIJ9gj+4hjM7z3r+y
cmzgdowK47JgVCW/lDzD3fR1XUpktQZXPDXjdIxc32zrWbOGDGczoT6LLYZuiSae
K3za2mkoTvD1LytSw+ZuHDEdaTHFSxH08ExDxn+Py5XmZs5R3DpWpt77MbFnp3TX
FWwBSCOGoioyt92Mx7Tb9M4laiL1QVh0EjadBLMiMTJhAgMBAAE=
-----END PUBLIC KEY-----
"""
def run(args,**kw):return subprocess.run(list(map(str,args)),check=True,**kw)
def hashfile(p):
    with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def save(p,d):Path(p).write_text(json.dumps(d,indent=2))
def probe(p):
    r=json.loads(run(['ffprobe','-v','error','-select_streams','v:0','-count_frames','-show_entries','stream=width,height,avg_frame_rate,nb_read_frames,codec_name','-of','json',p],capture_output=True,text=True,timeout=120).stdout)['streams'][0]
    assert (int(r['width']),int(r['height']),r['avg_frame_rate'],int(r['nb_read_frames']))==(W,H,'30/1',N),r
    return r
def source(w):
    out=w/'source'
    candidates=list(w.glob('source.*'))
    if not candidates:
        run([sys.executable,'-m','yt_dlp','--no-playlist','--no-progress','--socket-timeout','15','--retries','1','--fragment-retries','1','--extractor-retries','1','--max-filesize','150M','-f','bestvideo[width=1440][height=2560][fps=30][ext=mp4]/bestvideo[width=1440][height=2560][fps=30]','-o',str(out)+'.%(ext)s','https://www.youtube.com/watch?v='+SOURCE_ID],timeout=160)
        candidates=list(w.glob('source.*'))
    assert len(candidates)==1,'No single verified source; stop before full render'
    p=candidates[0];info=probe(p)
    sel='+'.join('eq(n\\,%d)'%i for i in SAMPLE)
    raw=run(['ffmpeg','-v','error','-threads','2','-i',p,'-vf','select='+sel+',scale=8:14:flags=area,format=gray','-fps_mode','vfr','-f','rawvideo','-threads','1','-'],capture_output=True,timeout=120).stdout
    expected=base64.b64decode(FINGERPRINT)
    assert len(raw)==len(expected)==len(SAMPLE)*112,(len(raw),len(expected))
    err=np.abs(np.frombuffer(raw,np.uint8).astype(np.int16)-np.frombuffer(expected,np.uint8).astype(np.int16)).reshape(-1,112)
    mae=err.mean(1)
    assert max(mae)<=3.0 and float(mae.mean())<=1.5,('Source mismatch vs uploaded reference',mae.tolist())
    packet=run(['ffmpeg','-v','error','-i',p,'-map','0:v:0','-c','copy','-f','hash','-hash','sha256','-'],capture_output=True,text=True,timeout=60).stdout.strip()
    required=os.environ.get('EXPECTED_PACKET_HASH','')
    assert not required or packet==required,'Different media than accepted gate'
    receipt={'file_sha256':hashfile(p),'uploaded_reference_sha256':LOCAL_SHA,'exact_file_sha256_match':hashfile(p)==LOCAL_SHA,'source_stream_hash':packet,'sample_luma_mae':mae.tolist(),'probe':info,'note':'Visual identity screen only; final exact uploaded-file comparison still required.'}
    print('SOURCE_RECEIPT',json.dumps(receipt),flush=True)
    return p,receipt
def pipe_rgb(p,ids):
    if len(ids)==ids[-1]-ids[0]+1:
        sel='between(n\\,%d\\,%d)'%(ids[0],ids[-1])
    else:sel='+'.join('eq(n\\,%d)'%i for i in ids)
    return subprocess.Popen(['ffmpeg','-nostdin','-v','error','-threads','3','-i',str(p),'-vf','select='+sel,'-fps_mode','vfr','-an','-pix_fmt','rgb24','-f','rawvideo','-threads','1','-'],stdout=subprocess.PIPE)
def read_exact(f,n):
    b=bytearray()
    while len(b)<n:
        d=f.read(n-len(b))
        if not d:raise EOFError('Truncated reference RGB')
        b.extend(d)
    return b
def bake(src,ids,cache,tol,binary):
    cache.mkdir(exist_ok=True)
    dec=pipe_rgb(src,ids)
    try:
        if ids[-1]-ids[0]+1==len(ids):
            run([binary,W,H,tol,cache,ids[0],len(ids)],stdin=dec.stdout)
        else:
            for i in ids:run([binary,W,H,tol,cache,i,1],input=read_exact(dec.stdout,W*H*3))
        assert not dec.stdout.read(1),'Extra decoded reference frames'
        assert dec.wait()==0
    finally:
        if dec.poll() is None:dec.kill()
    assert all((cache/f'frame_{i:06d}.qmsz').exists() for i in ids)
def blender(ids,cache,out):
    out.mkdir(exist_ok=True)
    env=dict(os.environ,LIBGL_ALWAYS_SOFTWARE='1',MESA_GL_VERSION_OVERRIDE='4.5')
    run(['xvfb-run','-a','-s','-screen 0 1600x2560x24','blender','-b','--threads','4','--python-exit-code','1','--python',ROOT/'done_exact/blender_adapter.py','--','--cache',cache,'--out',out,'--frames',','.join(map(str,ids))],env=env)
    receipt=json.loads((out/'render_receipt.json').read_text())
    assert receipt['blender'].startswith('5.0.1') and receipt['no_image_textures'] and receipt['fps']==30
    assert [x['frame'] for x in receipt['frames']]==ids
    for x in receipt['frames']:
        assert hashfile(out/f"{x['frame']:06d}.png")==x['sha256']
    return receipt
def qa(src,ids,out):
    dec=pipe_rgb(src,ids);metrics=[]
    try:
        for i in ids:
            ref=np.frombuffer(read_exact(dec.stdout,W*H*3),np.uint8).reshape(H,W,3)
            im=np.asarray(Image.open(out/f'{i:06d}.png').convert('RGB'))
            assert im.shape==ref.shape
            d=im.astype(np.int16)-ref.astype(np.int16);mae=float(np.mean(np.abs(d)));mse=float(np.mean(d.astype(np.float32)**2))
            metrics.append({'frame':i,'mae':mae,'max_abs':int(np.max(np.abs(d))),'psnr':round(10*math.log10(255**2/mse),4) if mse else 100.0})
        assert not dec.stdout.read(1) and dec.wait()==0
    finally:
        if dec.poll() is None:dec.kill()
    return metrics
def seal(files,output,receipt):
    output.mkdir(parents=True,exist_ok=True)
    buf=io.BytesIO()
    with zipfile.ZipFile(buf,'w',compression=zipfile.ZIP_STORED) as z:
        for name,p in files:z.write(p,name)
    plain=buf.getvalue(); key=AESGCM.generate_key(bit_length=256); nonce=os.urandom(12)
    aad=('KAY-DONE:'+os.environ.get('GITHUB_RUN_ID','local')+':'+str(receipt['frames'][0])+':'+str(receipt['frames'][-1])).encode()
    ciphertext=AESGCM(key).encrypt(nonce,plain,aad)
    pub=serialization.load_pem_public_key(PUBLIC)
    wrapped=pub.encrypt(key,padding.OAEP(mgf=padding.MGF1(hashes.SHA256()),algorithm=hashes.SHA256(),label=None))
    (output/'render.enc').write_bytes(ciphertext)
    receipt.update({'sealed_sha256':hashlib.sha256(ciphertext).hexdigest(),'plaintext_zip_sha256':hashlib.sha256(plain).hexdigest(),'nonce_b64':base64.b64encode(nonce).decode(),'wrapped_key_b64':base64.b64encode(wrapped).decode(),'aad':aad.decode(),'cipher':'AES-256-GCM + RSA-OAEP-SHA256','source_movie_uploaded':False})
    save(output/'receipt.json',receipt)
def main():
    p=argparse.ArgumentParser();p.add_argument('--mode',choices=['gate','full'],required=True);p.add_argument('--start',type=int,default=0);p.add_argument('--end',type=int,default=N-1);p.add_argument('--tol',type=int,default=1);a=p.parse_args()
    w=Path(os.environ['RUNNER_TEMP'])/'done_exact';w.mkdir(exist_ok=True)
    src,srec=source(w)
    ids=[0,167,350,467,650,870,970,1065,1103] if a.mode=='gate' else list(range(a.start,a.end+1))
    assert all(0<=i<N for i in ids)
    binary=w/'region_bake';run(['g++','-O3','-std=c++17',ROOT/'shredder/tools/region_bake.cpp','-lz','-o',binary])
    cache=w/'cache';out=w/'png';tol=a.tol
    for attempt in range(2):
        bake(src,ids,cache,tol,binary);r=blender(ids,cache,out);metrics=qa(src,ids,out)
        failed=[m for m in metrics if m['max_abs']>4 or m['mae']>1.5]
        if not failed:break
        print('QA1_FAILED',failed[:8],flush=True)
        if tol==0 or attempt==1:raise RuntimeError('Blender output failed RGB quality checks')
        tol=0;shutil.rmtree(cache);shutil.rmtree(out)
    print('QA1_PASS',len(ids),'frames',flush=True)
    save(w/'rgb_qa.json',metrics)
    files=[('render_receipt.json',out/'render_receipt.json'),('rgb_qa.json',w/'rgb_qa.json')]
    if a.mode=='gate':
        files.extend((f'{i:06d}.png',out/f'{i:06d}.png') for i in ids)
        receipt={'mode':a.mode,'frames':ids,'source':srec,'tolerance':tol,'qa1':'PASS','artistic_review':'PENDING_PRIVATE_REVIEW'}
        seal(files,ROOT/'sealed',receipt)
        with open(os.environ['GITHUB_OUTPUT'],'a') as f:f.write(f"packet_hash={srec['source_stream_hash']}\ntolerance={tol}\n")
    else:
        target=w/'part.mp4'
        run(['ffmpeg','-v','error','-y','-framerate',FPS,'-start_number',ids[0],'-i',out/'%06d.png','-frames:v',len(ids),'-vf','scale=iw:ih:out_color_matrix=bt709:out_range=tv:flags=lanczos+accurate_rnd,format=yuv420p','-c:v','libx264','-preset','fast','-crf','12','-threads','4','-g','60','-keyint_min','60','-sc_threshold','0','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-color_range','tv','-movflags','+faststart',target])
        info=json.loads(run(['ffprobe','-v','error','-select_streams','v:0','-show_frames','-show_streams','-show_entries','stream=width,height,time_base,avg_frame_rate:frame=best_effort_timestamp','-of','json',target],capture_output=True,text=True,timeout=120).stdout)
        from fractions import Fraction
        st=info['streams'][0];tb=Fraction(st['time_base'])
        assert (st['width'],st['height'],st['avg_frame_rate'])==(W,H,'30/1')
        pts=[int(x['best_effort_timestamp'])*tb for x in info['frames']]
        assert len(pts)==len(ids) and all(t==Fraction(i,FPS) for i,t in enumerate(pts))
        print('QA2_PASS encoded frame count and PTS',len(pts),flush=True)
        # Round 3: decode the encoded shard and compare against the same source RGB.
        dec=pipe_rgb(src,ids);enc=subprocess.Popen(['ffmpeg','-v','error','-threads','2','-i',str(target),'-an','-pix_fmt','rgb24','-f','rawvideo','-threads','1','-'],stdout=subprocess.PIPE)
        scores=[]
        try:
            for i in ids:
                aa=np.frombuffer(read_exact(dec.stdout,W*H*3),np.uint8).astype(np.float32)
                bb=np.frombuffer(read_exact(enc.stdout,W*H*3),np.uint8).astype(np.float32)
                mse=float(np.mean((aa-bb)**2));score=10*math.log10(255**2/mse) if mse else 100
                scores.append(round(score,4))
            assert not dec.stdout.read(1) and not enc.stdout.read(1) and dec.wait()==enc.wait()==0
        finally:
            for proc in [dec,enc]:
                if proc.poll() is None:proc.kill()
        assert min(scores)>=36 and np.mean(scores)>=40,('Encoding fidelity below gate',min(scores),float(np.mean(scores)))
        print('QA3_PASS encoded RGB fidelity',min(scores),float(np.mean(scores)),flush=True)
        save(w/'encoding_qa.json',{'frame_ids':ids,'psnr':scores})
        files.extend([('part.mp4',target),('encoding_qa.json',w/'encoding_qa.json')])
        receipt={'mode':a.mode,'frames':ids,'source':srec,'tolerance':tol,'qa1':'PASS','qa2':'PASS','qa3':'PASS','encoded_min_psnr':min(scores),'encoded_mean_psnr':float(np.mean(scores)),'encoded_sha256':hashfile(target),'artistic_review':'PENDING_PRIVATE_REVIEW','audio':'preserve uploaded AAC track during private final assembly'}
        seal(files,ROOT/'sealed',receipt)
    print('SEALED_OUTPUT_READY',a.mode,ids[0],ids[-1],flush=True)
if __name__=='__main__':main()
