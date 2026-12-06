import hashlib,json
from pathlib import Path
root=Path(__file__).resolve().parents[1]
for line in (root/'SHA256.txt').read_text().splitlines():
    digest,rel=line.split('  ',1);p=(root/rel).resolve()
    if not p.is_relative_to(root) or not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest()!=digest:raise ValueError('Manifest mismatch '+rel)
for rel in ('START.md','SKILL.md','AUDIT.md','.github/workflows/production.yml','engine/zack-3d-short/ready/family_ready.blend','tools/voice.py','tools/evidence.py'):
    assert (root/rel).is_file(),rel
assert list((root/'.github'/'workflows').glob('*.yml'))==[root/'.github'/'workflows'/'production.yml']
assert not list(root.glob('zack-source.zip*'))
for p in root.rglob('*.py'):compile(p.read_bytes(),str(p),'exec')
print('Package inventory, hashes and syntax PASS; Blender production/visual QA not implied')
