#!/usr/bin/env python3
"""Ephemeral exact-reference transport. The repository stores public keys and
wrapped session keys. Source bytes and decrypted keys stay off the public branch.
"""
import argparse,base64,hashlib,json,os,re,subprocess,time,urllib.request,urllib.error
from pathlib import Path
REPO="18032010thanh-stack/watermelon-zack-cloud"
BRANCH="kay-done-better-than-perfect-20261213"
REQUEST=Path("done_exact/render-request.json")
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
def get_ciphertext(manifest, key):
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    from urllib.parse import urlsplit
    link = manifest["sealed_link"]
    nonce = base64.b64decode(link["nonce_b64"], validate=True)
    encrypted = base64.b64decode(link["ciphertext_b64"], validate=True)
    aad = f"kay-done-link:v1:{RUN}:{ATTEMPT}".encode()
    url = AESGCM(key).decrypt(nonce, encrypted, aad).decode()
    target = urlsplit(url)
    if target.scheme != "https" or not re.fullmatch(r"sdmntpr[a-z0-9]+\.oaiusercontent\.com", target.netloc):
        raise ValueError("Invalid ciphertext download host")
    request = urllib.request.Request(url, headers={"User-Agent": "Kay exact render"})
    try:
        with urllib.request.urlopen(request, timeout=90) as response:
            ciphertext = response.read(SOURCE_BYTES + 17)
    except urllib.error.HTTPError as error:
        raise RuntimeError(f"Ciphertext download returned HTTP {error.code}") from None
    except (urllib.error.URLError, TimeoutError):
        raise RuntimeError("Temporary ciphertext download was unavailable") from None
    if len(ciphertext) != SOURCE_BYTES + 16 or sha(ciphertext) != manifest["cipher_sha256"]:
        raise ValueError("Invalid source ciphertext size or SHA-256")
    return ciphertext

def config():
    request = json.loads(REQUEST.read_text())
    mode = request["mode"]
    if mode == "gate":
        shards = [(0, 275)]
    elif mode == "full":
        if not all(isinstance(request[k], int) and request[k] > 0 for k in ("gate_run", "gate_attempt")):
            raise ValueError("Invalid verified gate run and attempt")
        shards = [(0, 275), (276, 551), (552, 827), (828, 1103)]
    else:
        raise ValueError("Invalid render request mode")
    matrix = {"include": [{"start": a, "end": b} for a, b in shards]}
    with open(os.environ["GITHUB_OUTPUT"], "a") as output:
        print(f"mode={mode}", file=output)
        print("matrix=" + json.dumps(matrix, separators=(",", ":")), file=output)

def receive(shard):
    from cryptography.hazmat.primitives import hashes,serialization
    from cryptography.hazmat.primitives.asymmetric import padding
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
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
    assert manifest["algorithm"]=="AES-256-GCM + RSA-OAEP-SHA256"
    private=serialization.load_pem_private_key(PRIVATE.read_bytes(),password=None)
    key=private.decrypt(base64.b64decode(manifest["keys"][pubhash]["wrapped_key_b64"]),
        padding.OAEP(mgf=padding.MGF1(hashes.SHA256()),algorithm=hashes.SHA256(),label=None))
    assert len(key)==32
    dest = WORK / "source.mp4"
    temp = WORK / "source.pending"
    if dest.exists() or temp.exists():
        raise FileExistsError("Source path already exists")
    try:
        ciphertext = get_ciphertext(manifest, key)
        nonce = base64.b64decode(manifest["nonce_b64"], validate=True)
        aad = ("kay-done-input:v2:" + SOURCE_SHA).encode()
        plaintext = AESGCM(key).decrypt(nonce, ciphertext, aad)
        if len(plaintext) != SOURCE_BYTES or sha(plaintext) != SOURCE_SHA:
            raise ValueError("Uploaded source size or SHA-256 mismatch")
        with temp.open("xb") as output:
            output.write(plaintext)
        temp.replace(dest)
    finally:
        temp.unlink(missing_ok=True)
        PRIVATE.unlink(missing_ok=True)
    print("EXACT_UPLOADED_INPUT_READY", SOURCE_SHA, SOURCE_BYTES, flush=True)

def render_identity():
    dependencies = (
        "done_exact/production.py", "done_exact/blender_adapter.py",
        "shredder/render/render_mesh.py", "shredder/tools/region_bake.cpp",
        "shredder/render_control/runtime/setup-blender.sh",
    )
    return sha("".join(sha(Path(path).read_bytes()) for path in dependencies).encode())

def mark_gate():
    r=json.loads(Path("sealed/receipt.json").read_text())
    assert r["mode"]=="gate" and r["qa1"]=="PASS" and r["source"]["exact_file_sha256_match"]
    p=Path("gate-ready");p.mkdir(exist_ok=True)
    m={"run_id":RUN,"run_attempt":ATTEMPT,"source_sha256":SOURCE_SHA,
       "tolerance":r["tolerance"],"packet_hash":r["source"]["source_stream_hash"],
       "render_identity":render_identity(),"qa1":"PASS"}
    (p/"marker.json").write_text(json.dumps(m))
def wait_gate():
    request = json.loads(REQUEST.read_text())
    gate_run = str(request["gate_run"])
    gate_attempt = str(request["gate_attempt"])
    run = api(f"actions/runs/{gate_run}/attempts/{gate_attempt}")
    if (run["head_branch"] != BRANCH or run["conclusion"] != "success"
            or run["workflow_id"] != int(os.environ["DONE_WORKFLOW_ID"])):
        raise ValueError("Gate did not succeed on the expected branch and workflow")
    folder = Path("gate-ready")
    folder.mkdir(exist_ok=True)
    subprocess.run(
        ["gh", "run", "download", gate_run, "--repo", REPO, "--name",
         f"DONE_EXACT_GATE_ATTEMPT_{gate_attempt}", "--dir", str(folder)],
        check=True, timeout=60,
    )
    marker = json.loads((folder / "marker.json").read_text())
    if (
        marker["run_id"] != gate_run or marker["run_attempt"] != gate_attempt
        or marker["source_sha256"] != SOURCE_SHA or marker["qa1"] != "PASS"
        or marker["render_identity"] != render_identity()
        or marker["tolerance"] not in (0, 1)
        or not re.fullmatch(r"SHA256=[a-f0-9]{64}", marker["packet_hash"])
    ):
        raise ValueError("Gate receipt does not match the full render request")
    with open(os.environ["GITHUB_OUTPUT"], "a") as output:
        print(f"tolerance={marker['tolerance']}", file=output)
        print(f"packet_hash={marker['packet_hash']}", file=output)

if __name__=="__main__":
    context()
    p=argparse.ArgumentParser();p.add_argument("command",choices=["config","keygen","receive","mark-gate","wait-gate"]);p.add_argument("--shard",type=int,default=0);a=p.parse_args()
    if a.command=="config":config()
    elif a.command=="keygen":keygen(a.shard)
    elif a.command=="receive":receive(a.shard)
    elif a.command=="mark-gate":mark_gate()
    else:wait_gate()
