#!/usr/bin/env python3
"""Encrypt authorized private source to ephemeral runner public keys.
Run locally. Neither AES keys nor plaintext are written to a git directory.
"""
import argparse,base64,hashlib,json,os
from pathlib import Path
from cryptography.hazmat.primitives import hashes,serialization
from cryptography.hazmat.primitives.asymmetric import padding
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

def sha(b):return hashlib.sha256(b).hexdigest()
def main():
    p=argparse.ArgumentParser();p.add_argument('--source',required=True);p.add_argument('--public-dir',required=True);p.add_argument('--out',required=True);p.add_argument('--request',required=True);p.add_argument('--run',required=True);p.add_argument('--part-bytes',type=int,default=3000000)
    a=p.parse_args();out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
    data=Path(a.source).read_bytes();key=AESGCM.generate_key(bit_length=256);nonce=os.urandom(12)
    aad=('shredder:'+a.request+':'+a.run).encode();cipher=AESGCM(key).encrypt(nonce,data,aad)
    manifest={'request_id':a.request,'run_id':a.run,'source_sha256':sha(data),'source_bytes':len(data),'aad':aad.decode(),'nonce':base64.b64encode(nonce).decode(),'ciphertext_sha256':sha(cipher),'keys':{},'parts':[]}
    for public in sorted(Path(a.public_dir).rglob('*.public.pem')):
        content=public.read_bytes();receipt=json.loads(public.with_suffix('.json').read_text())
        assert receipt['run_id']==a.run and receipt['request_id']==a.request
        assert receipt['public_key_sha256']==sha(content)
        rsa=serialization.load_pem_public_key(content)
        wrapped=rsa.encrypt(key,padding.OAEP(mgf=padding.MGF1(hashes.SHA256()),algorithm=hashes.SHA256(),label=None))
        manifest['keys'][sha(content)]={'shard':receipt['shard'],'run_attempt':receipt['run_attempt'],'wrapped_key':base64.b64encode(wrapped).decode()}
    assert len(manifest['keys'])==4,'Expected exactly four current runner public keys'
    for i,start in enumerate(range(0,len(cipher),a.part_bytes)):
        chunk=cipher[start:start+a.part_bytes];path=out/f'input.part{i:03d}.enc';path.write_bytes(chunk)
        manifest['parts'].append({'path':'shredder/data/'+path.name,'bytes':len(chunk),'sha256':sha(chunk)})
    (out/'secure_payload.pending.json').write_text(json.dumps(manifest,indent=2))
    fd=os.open(out/'ephemeral-key.private',os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,'wb') as f:f.write(key)
    print(json.dumps({'ciphertext_bytes':len(cipher),'parts':len(manifest['parts']),'wrapped_keys':len(manifest['keys']),'source_sha256':sha(data)}))
if __name__=='__main__':main()
