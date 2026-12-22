"""Evidence-driven technical verifier. Deliberately does not turn a metric into visual approval."""
import hashlib,json,math
from pathlib import Path

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def verify(bake,folder,expected,adapter=None):
 folder=Path(folder);b=json.loads(Path(bake).read_text());r=json.loads((folder/'r01_render_receipt.json').read_text());rows=[json.loads(x) for x in (folder/'frame_receipts.jsonl').read_text().splitlines() if x]
 if r['bake_sha256']!=sha(bake) or r['frames_rendered']!=expected or [x['frame'] for x in rows]!=expected:raise ValueError('Render identity/coverage mismatch')
 if adapter and r['sets_sha256']!=sha(adapter):raise ValueError('Adapter differs from frozen source')
 if sorted(int(p.stem) for p in folder.glob('*.png'))!=sorted(expected):raise ValueError('Extra or missing PNG')
 for x in rows:
  p=folder/f"{x['frame']:04}.png"
  if sha(p)!=x['png_sha256']:raise ValueError('Frame bytes differ')
 all_obs=[json.loads(x) for x in (folder/'master_observations.jsonl').read_text().splitlines() if x];obs={x['frame']:x for x in all_obs}
 if not set(expected)<=set(obs):raise ValueError('Missing Blender observations')
 selected=[obs[f] for f in expected]
 errors=[p[k] for o in selected for p in o['props'].values() for k in ('attachment_error','nominal_grip_error') if k in p]
 warnings=[];heads=[v for o in selected for v in o['subjects'].values()]
 if not all(v['head_in_frame'] for v in heads):warnings.append('At least one marked subject head center outside frame')
 # Check that repeated same-frame callbacks remain absolute for measured states.
 repeat_errors=[]
 for o in all_obs:
  canonical=obs[o['frame']]
  for ident,p in o['props'].items():
   if ident in canonical['props']:repeat_errors.append(math.dist(p['origin'],canonical['props'][ident]['origin']))
 if max(repeat_errors,default=0)>.001:raise ValueError('Repeated absolute frame produced divergent transform')
 fx=[p for o in selected for p in o.get('bitmap_fx',{}).values()]
 if any(p['shadow']!=(p['kind']=='smoke') for p in fx):raise ValueError('V7 particle shadow policy changed')
 result={'test':'TECHNICAL_PASS_WITH_VISUAL_REVIEW_REQUIRED','shot':r['shot_id'],'frames':len(expected),'selected':expected,'render_engine':r['render_engine'],'blender':r['blender_version'],'resolution':r['resolution'],'lighting':r['lighting_profile'],'max_nominal_anchor_error':max(errors,default=None),'max_repeat_position_error':max(repeat_errors,default=0),'subject_centers_in_frame':sum(x['head_in_frame'] for x in heads),'subject_checks':len(heads),'fx_observations':len(fx),'fx_visible':sum(x['visible'] for x in fx),'warnings':warnings,'visual':'NOT_APPROVED','render_seconds':r['render_seconds'],'bake_sha256':sha(bake),'adapter_sha256':r['sets_sha256']}
 (folder/'master_quality.json').write_text(json.dumps(result,indent=2)+'\n');return result

def plan_segments(count,chunk):
 if count<1 or chunk<1:raise ValueError('Invalid render scope')
 return [(i,min(i+chunk-1,count)) for i in range(1,count+1,chunk)]

def verify_ranges(count,ranges):
 flat=[f for lo,hi in sorted(ranges) for f in range(lo,hi+1)]
 if flat!=list(range(1,count+1)):raise ValueError('Gap, overlap or duplicate range')
 return True
