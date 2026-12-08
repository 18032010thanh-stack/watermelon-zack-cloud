"""Install only project-specific set and cosmetics into the pinned author checkout."""
from pathlib import Path
import os, shutil
root=Path(os.environ.get('ENGINE_ROOT','engine'))
render=root/'bounce'/'render'
for ext in ('py','json'):
    shutil.copyfile(Path(__file__).parent/('house.'+ext),render/'setlib'/('grandpa_house.'+ext))
shutil.copyfile(Path(__file__).parent/'cosmetics.py',render/'remake_cosmetics.py')
p=render/'blender_render.py'
s=p.read_text()
needle='    rig["root"].rotation_mode = "XYZ"'
addition='    from remake_cosmetics import customize\n    customize(name, rig)\n'
if addition not in s:
    if needle not in s: raise RuntimeError('Pinned renderer hook missing')
    p.write_text(s.replace(needle,addition+needle,1))
