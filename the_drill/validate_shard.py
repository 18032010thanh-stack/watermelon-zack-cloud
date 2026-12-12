"""Strict artifact/cadence checks, separate from subjective visual approval."""
import pathlib,json,struct,hashlib,sys,subprocess
p=pathlib.Path(sys.argv[1]);r=json.loads((p/'receipt.json').read_text());fs=sorted((p/'frames').glob('f_*.png'))
assert r['mode']=='final' and r['no_images'] and r['blender']=='5.0.1'
assert [int(f.stem[2:]) for f in fs]==r['frames']==list(range(r['start'],r['end']+1))
for f in fs:
    b=f.read_bytes();assert b[:8]==b'\x89PNG\r\n\x1a\n' and struct.unpack('>II',b[16:24])==(1080,1920)
    assert hashlib.sha256(b).hexdigest()==r['image_sha256'][f.name]
assert len(r['motion'])==len(fs)
# Only factual checks: geometry movement and decoded output, not "visual PASS".
assert all(len(m['actors'])==4 for m in r['motion'])
print('Verified',r['start'],r['end'],len(fs),'native frames')
