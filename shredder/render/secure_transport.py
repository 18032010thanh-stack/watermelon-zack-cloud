#!/usr/bin/env python3
"""Ephemeral, authenticated transport for one authorized render's source input.
Only ciphertext and public keys may leave the respective trusted workspaces.
The private RSA key is generated on the runner and never cached or uploaded.
"""
import argparse, base64, hashlib, json, os, sys, time, urllib.request, urllib.error
from pathlib import Path
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa, padding
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

def digest(b): return hashlib.sha256(b).hexdigest()

def keygen(out, request, shard):
    key=rsa.generate_private_key(public_exponent=65537,key_size=2048)
    priv=key.private_bytes(serialization.Encoding.PEM,serialization.PrivateFormat.PKCS8,serialization.NoEncryption())
    pub=key.public_key().public_bytes(serialization.Encoding.PEM,serialization.PublicFormat.SubjectPublicKeyInfo)
    prefix=Path(out);prefix.parent.mkdir(parents=True,exist_ok=True)
    fd=os.open(str(prefix)+'.private.pem',os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,'wb') as f:f.write(priv)
    Path(str(prefix)+'.public.pem').write_bytes(pub)
    receipt={'request_id':request,'shard':shard,'run_id':os.environ.get('GITHUB_RUN_ID','local'),
             'run_attempt':os.environ.get('GITHUB_RUN_ATTEMPT','1'),
             'public_key_sha256':digest(pub),'algorithm':'RSA2048 OAEP-SHA256 + AES256-GCM',
             'private_key_exported':False}
    Path(str(prefix)+'.public.json').write_text(json.dumps(receipt,indent=2))
    print(json.dumps(receipt))

def api_get(path):
    repo=os.environ['GITHUB_REPOSITORY'];token=os.environ.get('GH_TOKEN') or os.environ.get('GITHUB_TOKEN')
    if repo!='18032010thanh-stack/watermelon-zack-cloud':raise ValueError('Unexpected repository')
    headers={'Accept':'application/vnd.github+json','User-Agent':'Shredder-Authorized-Render','X-GitHub-Api-Version':'2022-11-28'}
    if token:headers['Authorization']='Bearer '+token
    req=urllib.request.Request('https://api.github.com/repos/'+repo+'/'+path,headers=headers)
    with urllib.request.urlopen(req,timeout=30) as response:return json.load(response)

def receive(args):
    private_path=Path(os.environ['SHREDDER_PRIVATE_KEY'])
    key=serialization.load_pem_private_key(private_path.read_bytes(),password=None)
    pub=key.public_key().public_bytes(serialization.Encoding.PEM,serialization.PublicFormat.SubjectPublicKeyInfo)
    public_hash=digest(pub);run_id=str(os.environ['GITHUB_RUN_ID'])
    branch=os.environ.get('GITHUB_REF_NAME','')
    if branch!='shredder-blender-20261211':raise ValueError('Unexpected input branch')
    if args.manifestpath!='shredder/data/secure_payload.json':raise ValueError('Unexpected manifest path')
    deadline=time.monotonic()+720;manifest=None
    print('WAITING_FOR_AUTHENTICATED_INPUT '+json.dumps({'request_id':args.request,'shard':args.shard,'run_id':run_id,'public_key_sha256':public_hash}),flush=True)
    while time.monotonic()<deadline:
        try:
            remote=api_get('contents/'+args.manifestpath+'?ref='+branch)
            candidate=json.loads(base64.b64decode(remote['content']))
            entry=candidate.get('keys',{}).get(public_hash)
            if str(candidate.get('run_id'))==run_id and candidate.get('request_id')==args.request and entry and entry.get('shard')==args.shard:
                manifest=candidate;break
        except urllib.error.HTTPError as exc:
            if exc.code not in (404,502,503):raise RuntimeError('Input manifest fetch rejected: '+str(exc.code)) from None
        except (urllib.error.URLError,TimeoutError):pass
        time.sleep(20)
    if manifest is None:raise TimeoutError('Authenticated input did not arrive within 12 minutes')
    aad=('shredder:'+args.request+':'+run_id).encode()
    if manifest.get('aad')!=aad.decode():raise ValueError('Input authentication context mismatch')
    ciphertext=bytearray()
    for part in manifest['parts']:
        if not isinstance(part.get('blob_sha'),str) or len(part['blob_sha'])!=40:raise ValueError('Invalid immutable data blob')
        remote=api_get('git/blobs/'+part['blob_sha'])
        chunk=base64.b64decode(remote['content'])
        if len(chunk)!=int(part['bytes']) or digest(chunk)!=part['sha256']:raise ValueError('Encrypted input part integrity mismatch')
        ciphertext.extend(chunk)
    if digest(ciphertext)!=manifest['ciphertext_sha256']:raise ValueError('Encrypted input integrity mismatch')
    wrapped=base64.b64decode(manifest['keys'][public_hash]['wrapped_key'])
    aes_key=key.decrypt(wrapped,padding.OAEP(mgf=padding.MGF1(hashes.SHA256()),algorithm=hashes.SHA256(),label=None))
    plaintext=AESGCM(aes_key).decrypt(base64.b64decode(manifest['nonce']),bytes(ciphertext),aad)
    if len(plaintext)!=manifest['source_bytes'] or digest(plaintext)!=manifest['source_sha256']:raise ValueError('Decrypted source integrity mismatch')
    dest=Path(args.out);dest.parent.mkdir(parents=True,exist_ok=True)
    fd=os.open(dest,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,'wb') as f:f.write(plaintext)
    private_path.unlink()
    print('AUTHENTICATED_INPUT_READY '+json.dumps({'source_sha256':manifest['source_sha256'],'bytes':len(plaintext),'run_id':run_id,'shard':args.shard,'plaintext_uploaded':False}),flush=True)

def main():
    p=argparse.ArgumentParser();subs=p.add_subparsers(dest='command',required=True)
    q=subs.add_parser('keygen');q.add_argument('--out',required=True);q.add_argument('--request',default=os.environ.get('TASK_REQUEST_ID',''));q.add_argument('--shard',default=os.environ.get('TASK_SHARD_ID',''))
    q=subs.add_parser('receive');q.add_argument('--manifestpath',required=True);q.add_argument('--request',required=True);q.add_argument('--shard',required=True);q.add_argument('--out',required=True)
    args=p.parse_args()
    if args.command=='keygen':keygen(args.out,args.request,args.shard)
    else:receive(args)
if __name__=='__main__':main()
