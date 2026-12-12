"""Plan two independent still requests using the established CI contract."""
import json,os
from pathlib import Path
from ci_contract import load_request
rows=[]
for variant in ('V1','V2'):
    path=f'discipline-stair/request_{variant.lower()}.json'
    checked=load_request(path)
    cfg=checked['config']
    for shard in checked['shards']:
        rows.append({'id':shard['id'],'variant':variant,'request':path,
                     'request_id':cfg['request_id'],'request_sha256':checked['raw_sha256']})
with open(os.environ['GITHUB_OUTPUT'],'a') as f:
    f.write('matrix='+json.dumps({'include':rows},separators=(',',':'))+'\n')
    f.write('parallel=6\n')
print(json.dumps({'requests':2,'jobs':len(rows),'frames_per_variant':3}))
