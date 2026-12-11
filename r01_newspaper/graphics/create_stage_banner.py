"""Add the actual festival-stage banner without regenerating existing approved print plates."""
from pathlib import Path
import json,shutil
root=Path(__file__).resolve().parent
helper=root/'build_graphics.py'
ns={'__file__':str(helper),'__name__':'r01_graphics_primitives'}
exec(compile(helper.read_text().split("PAPER='#fffef4'")[0],str(helper),'exec'),ns)
p=ns['Plate']('sign_festival_today',2000,1000,'#af001d')
p.rect([40,40,1920,920],stroke='#b8824d',width=8)
p.text('LỄ HỘI',[140,135,1720,310],k='sans_bold_italic',size=310,fill='#fff4d6')
p.text('THỊ TRẤN',[140,535,1720,310],k='sans_bold_italic',size=300,fill='#fff4d6')
p.save([128.0,130.0,146.0],'Festival stage banner: LỄ HỘI / THỊ TRẤN. No future-date wording. Root requested this variant for the festival/fire scene.')
entry=ns['META'][-1]
manifest_path=root/'graphics_manifest.json';manifest=json.loads(manifest_path.read_text());manifest['assets']=[x for x in manifest['assets'] if x['asset_id']!='sign_festival_today']+[entry];manifest_path.write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
print(root/'sign_festival_today.png')
