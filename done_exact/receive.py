#!/usr/bin/env python3
"""Ephemeral exact-reference transport. Only authenticated ciphertext, RSA public
keys and wrapped symmetric keys may be stored in this public repository.
Private keys and source video stay in the current runner's temporary directory.
"""
import argparse,base64,hashlib,json,os,re,subprocess,time,urllib.request,urllib.error
from pathlib import Path
REPO="18032010thanh-stack/watermelon-zack-cloud"
BRANCH="kay-done-better-than-perfect-20261213"
SOURCE_SHA="6cdea7175722e512f52bf45b5fb2d370a27ef9482c0f9d76b9b8969ab2a3a384"
SOURCE_BYTES=47982929
RUN=os.environ["GITHUB_RUN_ID"]
ATTEMPT=os.environ["GITHUB_RUN_ATTEMPT"]
WORK=Path(os.environ["RUNNER_TEMP"])/"done_exact"
PRIVATE=WORK/"input.private.pem"
PUBLIC=Path("key-public/input.public.pem")
def context():
    assert os.environ["GITHUB_REPOSITORY"]==REPO
    assert os.environ["GITHUB_REF_NAME"]==BRANCH
    assert RUN.isdigit() and ATTEMPT.isdigit()
def api(path):
    req=urllib.request.Request("https://api.github.com/repos/"+REPO+"/"+path,
        headers={"Authorization":"Bearer "+os.environ["GH_TOKEN"],
                 "Accept":"application/vnd.github+json","X-GitHub-Api-Version":"2022-11-28",
                 "User-Agent":"Kay-exact-authorized-source"})
    with urllib.request.urlopen(req,timeout=40) as response:return json.load(response)
def sha(b):return hashlib.sha256(b).hexdigest()
def keygen(shard):
    WORK.mkdir(parents=True,exist_ok=True)
    PUBLIC.parent.mkdir(parents=True,exist_ok=True)
    assert not PRIVATE.exists()
    os.umask(0o077)
    subprocess.run(["openssl","genpkey","-algorithm","RSA","-pkeyopt","rsa_keygen_bits:3072","-out",str(PRIVATE)],check=True,stderr=subprocess.DEVNULL)
    subprocess.run(["openssl","pkey","-in",str(PRIVATE),"-pubout","-out",str(PUBLIC)],check=True)
    receipt={"run_id":RUN,"run_attempt":ATTEMPT,"shard":shard,
             "source_sha256":SOURCE_SHA,"public_key_sha256":sha(PUBLIC.read_bytes()),
             "private_key_exported":False,"algorithm":"RSA-OAEP-SHA256"}
    (PUBLIC.parent/"receipt.json").write_text(json.dumps(receipt,indent=2))
    print("PUBLIC_KEY_READY",json.dumps(receipt),flush=True)
def receive(shard):
    from cryptography.hazmat.primitives import hashes,serialization
    from cryptography.hazmat.primitives.asymmetric import padding
    from cryptography.hazmat.primitives.ciphers.aead import ChaCha20Poly1305
    pubhash=sha(PUBLIC.read_bytes())
    path=f"done_exact/transport_{RUN}_{ATTEMPT}.json"
    deadline=time.monotonic()+720
    manifest=None
    print("WAITING_EXACT_SOURCE",path,shard,pubhash,flush=True)
    while time.monotonic()<deadline:
        try:
            raw=api("contents/"+path+"?ref="+BRANCH)
            x=json.loads(base64.b64decode(raw["content"]))
            e=x.get("keys",{}).get(pubhash)
            if str(x.get("run_id"))==RUN and str(x.get("run_attempt"))==ATTEMPT and e and e["shard"]==shard:
                manifest=x;break
        except urllib.error.HTTPError as e:
            if e.code not in (404,502,503):raise
        except (urllib.error.URLError,TimeoutError):pass
        time.sleep(12)
    if manifest is None:raise TimeoutError("Exact encrypted input manifest not supplied")
    assert manifest["source_sha256"]==SOURCE_SHA and manifest["source_bytes"]==SOURCE_BYTES
    assert manifest["algorithm"]=="ChaCha20-Poly1305 + RSA-OAEP-SHA256"
    private=serialization.load_pem_private_key(PRIVATE.read_bytes(),password=None)
    key=private.decrypt(base64.b64decode(manifest["keys"][pubhash]["wrapped_key_b64"]),
        padding.OAEP(mgf=padding.MGF1(hashes.SHA256()),algorithm=hashes.SHA256(),label=None))
    assert len(key)==32
    parts=manifest["parts"];assert len(parts)==16
    assert sum(x["plain_bytes"] for x in parts)==SOURCE_BYTES
    assert len({x["nonce_b64"] for x in parts})==len(parts)
    dest=WORK/"source.mp4";temp=WORK/"source.pending"
    assert not dest.exists() and not temp.exists()
    h=hashlib.sha256();n=0
    try:
        with temp.open("xb") as f:
            for i,x in enumerate(parts):
                assert x["index"]==i and re.fullmatch("[0-9a-f]{40}",x["blob_sha"])
                response=api("git/blobs/"+x["blob_sha"])
                cipher=base64.b64decode(response["content"])
                assert len(cipher)==x["cipher_bytes"]==x["plain_bytes"]+16
                assert hashlib.sha1(("blob "+str(len(cipher))+"\0").encode()+cipher).hexdigest()==x["blob_sha"]
                nonce=base64.b64decode(x["nonce_b64"]);assert len(nonce)==12
                aad=("kay-done-input:v1:"+SOURCE_SHA+":"+str(i)).encode()
                plain=ChaCha20Poly1305(key).decrypt(nonce,cipher,aad)
                assert len(plain)==x["plain_bytes"]
                f.write(plain);h.update(plain);n+=len(plain)
                print("INPUT_PART_OK",i,n,flush=True)
        assert n==SOURCE_BYTES and h.hexdigest()==SOURCE_SHA,"Uploaded source SHA-256 mismatch"
        temp.replace(dest)
    finally:
        temp.unlink(missing_ok=True)
        PRIVATE.unlink(missing_ok=True)
    print("EXACT_UPLOADED_INPUT_READY",SOURCE_SHA,n,flush=True)
def mark_gate():
    r=json.loads(Path("sealed/receipt.json").read_text())
    assert r["mode"]=="gate" and r["qa1"]=="PASS" and r["source"]["exact_file_sha256_match"]
    p=Path("gate-ready");p.mkdir(exist_ok=True)
    m={"run_id":RUN,"run_attempt":ATTEMPT,"source_sha256":SOURCE_SHA,
       "tolerance":r["tolerance"],"packet_hash":r["source"]["source_stream_hash"],"qa1":"PASS"}
    (p/"marker.json").write_text(json.dumps(m))
def wait_gate():
    p=Path("gate-ready");p.mkdir(exist_ok=True)
    marker=p/"marker.json";deadline=time.monotonic()+900
    while not marker.exists() and time.monotonic()<deadline:
        try:
            subprocess.run(["gh","run","download",RUN,"--repo",REPO,"--name","DONE_EXACT_GATE_ATTEMPT_"+ATTEMPT,"--dir",str(p)],
                capture_output=True,timeout=40)
            if marker.exists():break
            jobs=api("actions/runs/"+RUN+"/jobs?per_page=100").get("jobs",[])
            for job in jobs:
                if job["name"]=="render-0-275" and job["status"]=="completed" and job["conclusion"]!="success":
                    raise RuntimeError("Risk-frame gate failed; skip full render")
        except (urllib.error.URLError,TimeoutError,subprocess.TimeoutExpired):pass
        time.sleep(15)
    assert marker.exists(),"No successful risk-frame gate"
    m=json.loads(marker.read_text())
    assert m["run_id"]==RUN and m["run_attempt"]==ATTEMPT and m["source_sha256"]==SOURCE_SHA and m["qa1"]=="PASS"
    assert m["tolerance"] in (0,1)
    with open(os.environ["GITHUB_OUTPUT"],"a") as f:f.write("tolerance="+str(m["tolerance"])+"\npacket_hash="+m["packet_hash"]+"\n")
    print("GATE_READY",json.dumps(m),flush=True)
if __name__=="__main__":
    context()
    p=argparse.ArgumentParser();p.add_argument("command",choices=["keygen","receive","mark-gate","wait-gate"]);p.add_argument("--shard",type=int,default=0);a=p.parse_args()
    if a.command=="keygen":keygen(a.shard)
    elif a.command=="receive":receive(a.shard)
    elif a.command=="mark-gate":mark_gate()
    else:wait_gate()
