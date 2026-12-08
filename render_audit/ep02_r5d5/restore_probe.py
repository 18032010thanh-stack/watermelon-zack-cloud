"""Sparse native preview using author renderer, full immutable bake, fallback only.
Invoke on authorized GitHub Actions runner for R5D4; no production approval.
"""
import os,sys,json,hashlib,pathlib,math,time,zipfile,collections
from pathlib import Path

def req(x,m):
    if not x: raise RuntimeError(m)
def sha(b): return hashlib.sha256(b).hexdigest()
def digest(p):
    h=hashlib.sha256()
    with open(p,'rb') as f:
        for chunk in iter(lambda:f.read(1<<20),b''): h.update(chunk)
    return h.hexdigest()
def write(p,d):
    p=Path(p);p.write_text(json.dumps(d,indent=2,ensure_ascii=False))

def load_job(package,beat):
    with zipfile.ZipFile(package) as z:
        req(z.testzip() is None,'ZIP integrity')
        m=json.loads(z.read('BATCH_CANDIDATE.json')); ev=json.loads(z.read('continuity/NATIVE_EVIDENCE_R5D4.json')); graph=json.loads(z.read('continuity/OWNER_EVENT_PLAN.json'))
        s=next(s for s in m['segments'] if s['id']==beat); raw=z.read(s['path']);req(sha(raw)==s['sha256'],'bake hash')
        d=json.loads(raw);req(len(d['frames'])==s['frames'] and d['fps']==24,'frame coverage')
        selected=[v for v in ev['visual_probe_selection'] if v['beat']==beat];req(selected and all(v['bake_sha256']==s['sha256'] for v in selected),'probe identity')
        events={e['id']:e for e in graph['events']};rows={}
        for v in selected:
            e=events[v['event']];owner=next(a for a,o in graph['identities'][beat].items() if o==e['owner']);req(e['kind']=='restore','unexpected event')
            for f in v['local_frames']:
                req(1<=f<=s['frames'],'frame out of range');rows.setdefault(f,[]).append({'event':e['id'],'owner':owner,'source':e['source'],'global_frame':s['global_first']+f-1})
        modules={}
        for k in ('shadow_candidate_adapter','lamp_reference'):
            ns={};exec(compile(z.read('runtime/'+k+'.py'),k+'.py','exec'),ns);modules[k]=ns
        tracks=modules['shadow_candidate_adapter']['plan'](d);req(not tracks['missing'],'missing tracks')
        profiles=json.loads(z.read('runtime/LAMP_REFERENCE_PROFILES.json'));modules['lamp_reference']['validate_lamp_plan'](d,profiles)
        return s,d,rows,modules,profiles,tracks

def main():
    import bpy
    from mathutils import Vector
    req(os.environ.get('GITHUB_ACTIONS')=='true','GitHub Actions only')
    req(os.environ.get('RC1_RENDER_INPUT_AUTHORIZED')=='1','render input authorization required')
    args=sys.argv[sys.argv.index('--')+1:];req(len(args)==3,'expected package beat outdir');package,beat,out=args;out=Path(out).resolve();out.mkdir(parents=True,exist_ok=True);(out/'frames').mkdir(exist_ok=True)
    s,data,selected,modules,profiles,tracks=load_job(package,beat);src_hash=s['sha256'];root=Path.cwd();author=root/'engine/bounce/render/blender_render.py';sets_path=author.with_name('sets.py')
    req(digest(author)=='77a85c97b1ec1a3e00bd2c32dd770f15a306d145fb52e7a5246df171e053a33f' and digest(sets_path)=='487575bd32384d97447e6d92ad01eb362689dd945875c8ae8ed6c8ddf334e261','author drift')
    city=Path(bpy.data.filepath);native_hash=digest(city);req(native_hash=='343f04b51ff2d01c46dc9eab9b1773e885ac18041074a64ebf563d5bbeff95f9','city drift')
    native=set(bpy.context.scene.objects);native_names={o.name for o in native};req(len(native)==20401,'native count');before={o:(o.data,o.parent,tuple(tuple(r) for r in o.matrix_basis),o.hide_render,o.hide_viewport) for o in native}
    def attest_native():
        req(native.issubset(set(bpy.context.scene.objects)),'native missing')
        for o,(d,p,m,hr,hv) in before.items():req(o.data==d and o.parent==p and tuple(tuple(r) for r in o.matrix_basis)==m and o.hide_render==hr and o.hide_viewport==hv,'native geometry drift '+o.name)
    sys.path[:0]=[str(root/'engine/bounce'/p) for p in ('core','moves','camera','render')]+[str(root/'engine/blender')]
    import sets as bsets
    bsets.SET_LOOK['modern_city_native']='night';lights={};props={};rows=[];frames=data['frames'];n=len(frames)
    import copy,shots
    from mathutils import Matrix
    owner,first,last,attached,cut,exposure={'B01':('resident',205,216,217,5,.7),'B10':('helper',172,183,184,6,0.)}[beat]
    original=copy.deepcopy(data)
    previous=Path('source/r5d6')
    prior=json.loads((previous/'full_bake.json').read_text())
    receipt=json.loads((previous/'receipt.json').read_text())
    req(receipt['bake_sha256']==src_hash and receipt['native_sha256']==native_hash,'prior identity')
    req(prior['actors']==data['actors'] and len(prior['frames'])==n,'prior coverage')
    for f,g in zip(frames,prior['frames']):
        req({k:v for k,v in f.items() if k!='cam'}=={k:v for k,v in g.items() if k!='cam'},'noncamera drift')
        f['cam']=copy.deepcopy(g['cam'])
    entry=data['rc1_conditional_shadow_tracks'][owner];shadow=entry['actor']
    branch=entry['branches']['restore_if_verified']
    req(len(branch)==n and entry['default']=='fallback','invalid branch')
    # Diagnostic-only branch: actual source condition must be proven below on the rig.
    # Original source and original binding metadata remain unchanged.
    for i in range(first,n+1):frames[i-1]['actors'][shadow]=copy.deepcopy(branch[i-1]['actor'])
    data['look']={'exposure':exposure} if exposure else 'night'
    event=next(e for es in selected.values() for e in es if e['owner']==owner)
    selected={i:[dict(event,global_frame=s['global_first']+i-1)] for i in (first-1,first+5,last,attached)}
    # Choose one shot-level camera angle based on static framing and visibility.
    scene0=bpy.context.scene;dg=bpy.context.evaluated_depsgraph_get()
    indices=[i for i,f in enumerate(frames,1) if f['cut']==cut];req(all(i in indices for i in selected),'sample crosses cut')
    originals={i:copy.deepcopy(frames[i-1]['cam']) for i in indices}
    def points(i):
        pts=[]
        for name in (owner,shadow):
            st=frames[i-1]['actors'][name]
            if not st['vis']:continue
            p=Vector(st['loc']);sc=1. if name==owner else branch[i-1]['scale'][2]
            pts.extend([p+Vector((0,0,sc*h)) for h in (1.,3.,4.5)])
        return pts
    def transform(i,angle,factor):
        c=copy.deepcopy(originals[i]);mid=sum(points(i),Vector())/len(points(i))
        off=Vector(c['pos'])-Vector(c['target'])
        c['pos']=list(mid+factor*(Matrix.Rotation(math.radians(angle),3,'Z')@off));c['target']=list(mid);c['sx']=c['sy']=0.
        return c
    stats=[]
    for angle in (0,45,-45,90,-90):
        for factor in (1.,1.2):
            clear=0;total=0;worst=1.;separation=[]
            for i in (first-1,first+5,last):
                c=transform(i,angle,factor);o=Vector(c['pos']);pts=points(i);good=0
                for p in pts:
                    u,v,d=shots.project(c,p);dr=p-o
                    good+=bool(d>0 and .06<=u<=.94 and .06<=v<=.94 and not scene0.ray_cast(dg,o,dr.normalized(),distance=max(.001,dr.length-.1))[0])
                clear+=good;total+=len(pts);worst=min(worst,good/len(pts))
                if len(pts)==6:
                    u0=shots.project(c,pts[1])[0];u1=shots.project(c,pts[4])[0];separation.append(abs(u1-u0))
            stats.append({'angle':angle,'factor':factor,'clear':clear,'total':total,'worst':worst,'separation':sum(separation)/len(separation)})
    best=max(stats,key=lambda x:(x['worst'],x['clear'],min(x['separation'],.25),-abs(x['angle']),-abs(x['factor']-1)))
    for i in indices:frames[i-1]['cam']=transform(i,best['angle'],best['factor'])
    write(out/'restore-candidate.json',{'status':'DIAGNOSTIC_ONLY','owner':owner,'branch':'restore_if_verified','source_event':event,'interval':[first,last,attached],'camera':best,'all_camera_candidates':stats,'exposure':exposure})
    print('RESTORE_CAMERA',beat,json.dumps(best),flush=True)

    # Reuse the measured native red/white lens origins. These are reference candidates, not validated exposure.
    cars={'light_white':(((281.6654357910156,-343.7611083984375,4.10630464553833),(281.6758728027344,-338.7420959472656,4.07164192199707)),(296.6706848144531,-346.2516174316406,4.250007629394531),38,10000,0), 'light_white.001':(((372.9338073730469,-256.41790771484375,4.106303691864014),(367.914794921875,-256.4075012207031,4.0716400146484375)),None,64,3500,1)}
    def build(name,scene,look):
        req(name=='modern_city_native','wrong set');bsets.sky(scene,'night',look);v=look['sun'];bsets.sun(v['energy'],v['elev'],v['az'],v['color'],v['angle'],v.get('shadow',True))
        for k,p in modules['lamp_reference']['bind_reference_lamps'](scene,data,profiles,bsets).items():lights[k]=[p['light']]
        keys={k for f in frames for k in f['rc1_effect_cues'].get('headlights',{})}
        for k in sorted(keys):
            req(k in cars and scene.objects.get(k) is not None,'unknown headlight')
            origins,target,cone,power,axis=cars[k];obs=[]
            for j,p in enumerate(origins):
                l=bpy.data.lights.new('R5_probe_'+k+'_'+str(j),'SPOT');o=bpy.data.objects.new(l.name,l);scene.collection.objects.link(o);o.location=p
                direction=(Vector(target)-o.location) if target else Vector((0,1,0));o.rotation_euler=direction.to_track_quat('-Z','Y').to_euler();l.spot_size=math.radians(cone);l.spot_blend=.25 if target else .32;l.color=(1,.88,.70) if target else (1,.92,.8)
                for i,f in enumerate(frames,1):
                    on=f['rc1_effect_cues'].get('headlights',{}).get(k,{}).get('on',False);l.energy=power if on else 0;l.keyframe_insert('energy',frame=i)
                obs.append(o)
            lights[k]=obs
        return dict(night=True,look=look)
    bsets.build=build
    def bind(rigs,d):
        modules['shadow_candidate_adapter']['bind'](rigs,original,bsets,diagnostic_only=True)
        rig=rigs[shadow]
        for i,row in enumerate(branch,1):
            rig['root'].scale=row['scale'];rig['root'].keyframe_insert('scale',frame=i)
    def bind_props(rigs,d,held):
        sys.path.insert(0,str(root/'bo-scene-props'));import small_props,proplib;small_props.register()
        allkeys={k for f in frames for k in f['rc1_effect_cues']['props']}
        for k in sorted(allkeys):
            spec=next(f['rc1_effect_cues']['props'][k] for f in frames if k in f['rc1_effect_cues']['props']);owner=spec['parent_actor'];rig=rigs[owner]
            if spec.get('remove_only_original_beanie'):small_props.remove_bo_beanie(rig,owner)
            o=proplib.build(spec['kind'],parent=rig['parts'][spec['parent_part']]);o.location=spec.get('grip',spec.get('local_position'));o.rotation_euler=tuple(math.radians(x) for x in spec['rotation_degrees']);o.scale=(spec['scale'],)*3
            ls=[]
            for i,f in enumerate(frames,1):
                q=f['rc1_effect_cues']['props'].get(k,{});req(q and all(q.get(x)==spec.get(x) for x in ('kind','parent_actor','parent_part','grip','local_position','rotation_degrees','scale')),'prop topology changed')
                ls=small_props.set_lamps(o,q['on'] and f['actors'][owner]['vis'],frame=i);req(bool(ls),'prop lights missing')
            props[k]=(o,ls,spec);lights[k]=ls;held.setdefault(owner,[]).append(([o]+list(o.children_recursive),0,(n-1)/24+.0001))
    def aim(scene,rigs):
        for k,(o,ls,spec) in props.items():
            target=spec.get('target_actor')
            if not target:continue
            for i,f in enumerate(frames,1):
                scene.frame_set(i);bpy.context.view_layer.update();q=f['rc1_effect_cues']['props'][k];
                origin=o.matrix_world.translation.copy()
                targets=[]
                for part in ('Head','Torso'):
                    mesh=rigs[target]['parts'][part]; pts=[mesh.matrix_world@Vector(v) for v in mesh.bound_box];targets.append(sum(pts,Vector())/len(pts))
                # Aim physical flashlight from existing grip; two passes refine using the real lens origin.
                for step in range(2):
                    origin=o.matrix_world.translation.copy() if step==0 else ls[0].matrix_world.translation.copy()
                    rays=[(p-origin).normalized() for p in targets];v=sum(rays,Vector());req(v.length>.1,'degenerate target');local=o.parent.matrix_world.to_quaternion().inverted()@v.normalized();o.rotation_mode='QUATERNION';o.rotation_quaternion=Vector((0,1,0)).rotation_difference(local);bpy.context.view_layer.update()
                o.keyframe_insert('rotation_quaternion',frame=i)
                for l in ls:l.data.energy=300. if q['on'] else 0.;l.data.keyframe_insert('energy',frame=i)
    def render_selected(scene,cam,rigs,d,samples,res):
        req(samples==16 and res==[540,960] and scene.render.engine=='BLENDER_EEVEE','profile mismatch');aim(scene,rigs);attest_native()
        # Check all 12 returning frames against actual owner meshes and active light.
        proof=[]
        rr=rigs[owner];names={o.name for o in rr['collection'].objects}
        for i in range(first,last+1):
            scene.frame_set(i);bpy.context.view_layer.update();g=bpy.context.evaluated_depsgraph_get()
            parts={}
            for part in ('Head','Torso'):
                ob=rr['parts'][part];p=sum([ob.matrix_world@Vector(v) for v in ob.bound_box],Vector())/8
                hits=[]
                for l in lights[event['source']]:
                    o=l.matrix_world.translation;v=p-o;axis=l.matrix_world.to_quaternion()@Vector((0,0,-1))
                    hit,loc,no,idx,block,m=scene.ray_cast(g,o+v.normalized()*.04,v.normalized(),distance=max(.001,v.length-.05))
                    hits.append(bool(l.data.energy>0 and math.degrees(axis.angle(v))<=math.degrees(l.data.spot_size)/2 and (not hit or block.name in names)))
                parts[part]=any(hits)
            proof.append({'frame':i,'parts':parts,'passed':all(parts.values())})
        write(out/'beam-proof.json',{'owner':owner,'rows':proof,'scope':'geometry gate only; not visual approval'})
        print('RESTORE_BEAM_GATE',beat,sum(p['passed'] for p in proof),len(proof),flush=True)
        req(all(p['passed'] for p in proof),'HOLD: 12-frame beam gate failed; no diagnostic render')
        t0=time.monotonic()
        for i,events in sorted(selected.items()):
            scene.frame_set(i);bpy.context.view_layer.update();graph=bpy.context.evaluated_depsgraph_get();f=frames[i-1];req((cam.location-Vector(f['cam']['pos'])).length<.001,'camera drift')
            for a,st in f['actors'].items():req((rigs[a]['root'].location-Vector(st['loc'])).length<.001,'root drift '+a)
            for e in events:
                owner=e['owner'];tr=tracks['tracks'][owner];shadow=tr['actor'];r=rigs[owner];targets=[];measure=[]
                for part in ('Head','Torso'):
                    ob=r['parts'][part];pts=[ob.matrix_world@Vector(v) for v in ob.bound_box];targets.append((part,sum(pts,Vector())/len(pts)))
                req(e['source'] in lights and bool(lights[e['source']]),'missing bound event light '+e['source'])
                for l in lights[e['source']]:
                    o=l.matrix_world.translation;axis=l.matrix_world.to_quaternion()@Vector((0,0,-1));energy=l.data.energy
                    for part,p in targets:
                        v=p-o;angle=math.degrees(axis.angle(v));hit,loc,normal,idx,obj,matrix=scene.ray_cast(graph,o+v.normalized()*.04,v.normalized(),distance=max(.001,v.length-.05));belongs=bool(hit and obj.name in {x.name for x in r['collection'].objects});measure.append({'part':part,'light':l.name,'energy':energy,'angle_deg':angle,'half_cone_deg':math.degrees(l.data.spot_size)/2,'inside_cone':angle<=math.degrees(l.data.spot_size)/2,'first_hit':obj.name if hit else None,'first_hit_owner':belongs,'occlusion_proxy_clear':not hit or belongs,'distance':v.length})
                # Bounding box foot support proxy, not exact mesh collision. Ignore only the sampled shadow's own geometry.
                feet=[]; own_names={x.name for x in rigs[shadow]['collection'].objects}
                for part in ('Left Leg','Right Leg'):
                    ob=rigs[shadow]['parts'][part];pts=sorted([ob.matrix_world@Vector(v) for v in ob.bound_box],key=lambda p:p.z)[:4]
                    for p in pts:
                        origin=p+Vector((0,0,.25));down=Vector((0,0,-1));remaining=2.;hit=False;loc=None;obj=None
                        for _ in range(16):
                            if remaining<=0:break
                            hit,loc,normal,idx,obj,matrix=scene.ray_cast(graph,origin,down,distance=remaining)
                            if not hit or obj.name not in own_names:break
                            step=(origin-loc).length+.001;origin=loc+down*.001;remaining-=step;hit=False
                        feet.append({'part':part,'z':p.z,'hit':obj.name if hit else None,'delta':p.z-loc.z if hit else None,'native_support':bool(hit and obj.name in native_names)})
                rows.append(dict(e,local_frame=i,beam=measure,shadow_feet_proxy=feet,restore_approved=False))
            file=out/'frames'/f'{i:04d}.png';scene.render.filepath=str(file);bpy.ops.render.render(write_still=True);req(file.is_file() and file.stat().st_size>0,'missing frame')
            write(out/'checkpoint.json',{'status':'REVIEW_REQUIRED','beat':beat,'bake_sha256':src_hash,'frames':{p.name:digest(p) for p in (out/'frames').glob('*.png')},'rows':rows,'restore_approved':False})
        attest_native();req(digest(city)==native_hash,'city bytes changed');req(set(p.name for p in (out/'frames').glob('*.png'))=={f'{i:04d}.png' for i in selected},'sparse coverage')
        write(out/'receipt.json',{'status':'TECHNICAL_SPARSE_COMPLETE_REVIEW_REQUIRED','beat':beat,'bake_sha256':src_hash,'native_sha256':native_hash,'source_package_sha256':digest(package),'resolution':res,'samples':samples,'fps':24,'frames':{p.name:digest(p) for p in sorted((out/'frames').glob('*.png'))},'rows':rows,'seconds':time.monotonic()-t0,'restore_approved':False,'notes':'Fallback only; beam and bbox proxies, not visual approval. Headlight reference spotlights do not establish approved lens appearance.'})
    bake=out/'full_bake.json';write(bake,data)
    code=author.read_text();replacements={'# hand props (phone / camera)':'EP02_BIND(rigs,data)\n# hand props (phone / camera)','HELD = {}':'HELD = {}\nEP02_PROPS(rigs,data,HELD)','bpy.ops.wm.read_factory_settings(use_empty=True)':'# retain native scene','for ob in list(bpy.data.objects) + [cam.data]:':'for ob in [o for o in bpy.data.objects if o not in EP02_NATIVE] + [cam.data]:','bpy.ops.render.render(animation=True)':'EP02_RENDER(scene,cam,rigs,data,SAMPLES,RES)'}
    for old,new in replacements.items():req(code.count(old)==1,'author anchor drift');code=code.replace(old,new,1)
    sc=bpy.context.scene;sc.render.fps_base=1;sc.frame_step=1;sc.render.use_persistent_data=False
    sys.argv=['blender','--',str(bake),str(out/'frames'),'--res','540x960','--samples','16','--quality','preview','--blur','0','--dof','-1'];exec(compile(code,str(author),'exec'),dict(__file__=str(author),__name__='__main__',EP02_NATIVE=native,EP02_BIND=bind,EP02_PROPS=bind_props,EP02_RENDER=render_selected))

if __name__=='__main__':main()
