"""Private narration transfer for a public repository.
The only public output is authenticated encrypted episode audio and alignment.
BO_NARRATION_PAYLOAD is a GitHub Actions secret: base64 ZIP of EP01.txt, EP02.txt, key.bin.
Do not put it in Git history, workflow input, stdout or an artifact.
"""
import os,sys,base64,zipfile,io,tempfile,pathlib,subprocess,json,hashlib
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
def run():
    ep=sys.argv[1]
    if ep not in ("EP01","EP02"):raise ValueError("invalid episode")
    raw=os.environ.pop("BO_NARRATION_PAYLOAD","")
    if not raw:raise RuntimeError("missing BO_NARRATION_PAYLOAD")
    with zipfile.ZipFile(io.BytesIO(base64.b64decode(raw,validate=True))) as z:
        if sorted(z.namelist())!=["EP01.txt","EP02.txt","key.bin"]:raise ValueError("invalid manifest")
        if z.testzip():raise ValueError("bad archive")
        key=z.read("key.bin");source=z.read(ep+".txt")
    del raw
    if len(key)!=32 or len(source)>40000:raise ValueError("bad key/input")
    source.decode("utf-8-sig")
    script=(pathlib.Path(__file__).resolve().parent.parent/"bo-production-voice/google_vi.py")
    with tempfile.TemporaryDirectory(prefix="private-voice-") as tmp:
        p=pathlib.Path(tmp);(p/"narration.txt").write_bytes(source)
        dest=p/"voice";dest.mkdir()
        proc=subprocess.run([sys.executable,str(script),str(p/"narration.txt"),str(dest),"--model","small"],stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=os.environ.copy(),timeout=1200)
        # Raw errors may contain text; never print stdout/stderr to public logs.
        package=io.BytesIO()
        with zipfile.ZipFile(package,"w",compression=zipfile.ZIP_DEFLATED) as z:
            for name in ("narration.mp3","voice.json","alignment.json"):
                f=dest/name
                if f.is_file():z.write(f,name)
            z.writestr("execution.json",json.dumps({"episode":ep,"exit_code":proc.returncode,"input_sha256":hashlib.sha256(source).hexdigest()}))
            if proc.returncode:z.writestr("diagnostic.txt",proc.stderr[-12000:])
        nonce=os.urandom(12);aad=("bo-voice-v1:"+ep).encode()
        result=nonce+AESGCM(key).encrypt(nonce,package.getvalue(),aad)
        out=pathlib.Path("sealed-out");out.mkdir(exist_ok=True);(out/(ep+".aes")).write_bytes(result)
        print(ep+" encrypted output created; status "+("process completed" if proc.returncode==0 else "process failed (encrypted diagnostics)"))
        return proc.returncode
if __name__=="__main__":
    try:sys.exit(run())
    except Exception as e:
        print("Private voice failed:",type(e).__name__,file=sys.stderr);sys.exit(1)
