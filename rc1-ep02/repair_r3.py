"""EP02 targeted director revision. Keep the source bake, city, renderer and FPS.
The three beats are candidates until rendered. No automatic visual approval.
"""
from copy import deepcopy
from math import atan2, pi, isfinite


def ease(x):
    x = max(0., min(1., x))
    return x*x*(3.-2.*x)


def blend(a, b, u):
    if isinstance(a, bool) or isinstance(b, bool):
        return a
    if isinstance(a, (int,float)) and isinstance(b, (int,float)):
        return a+(b-a)*u
    if isinstance(a, list) and isinstance(b, list) and len(a)==len(b):
        return [blend(x,y,u) for x,y in zip(a,b)]
    if isinstance(a, dict) and isinstance(b, dict):
        return {k:blend(v,b[k],u) if k in b else deepcopy(v) for k,v in a.items()}
    return deepcopy(a)


def pose(a,b,u):
    if a['vis']!=b['vis']:
        return deepcopy(a)
    out=blend(a,b,u)
    out['yaw']=a['yaw']+((b['yaw']-a['yaw']+pi)%(2*pi)-pi)*u
    return out


def remap(data, segments):
    old=data['frames']; n=len(old)
    mapping=[]
    for dst_first,dst_last,src_first,src_last in segments:
        assert dst_first==len(mapping)+1
        mapping += [src_first-1+(src_last-src_first)*i/max(1,dst_last-dst_first) for i in range(dst_last-dst_first+1)]
    assert len(mapping)==n
    tracks=data.get('rc1_conditional_shadow_tracks',{})
    source_rows={k:t['branches']['restore_if_verified'] for k,t in tracks.items()}
    new=[]; rows={k:[] for k in tracks}
    for i,p in enumerate(mapping):
        a=int(p); b=min(a+1,n-1); u=p-a
        fa,fb=old[a],old[b]
        f=deepcopy(fa); f['t']=i/24
        # Never interpolate actors across the cut between two physical locations.
        if fa['cut']==fb['cut']:
            f['actors']={k:pose(v,fb['actors'][k],u) for k,v in fa['actors'].items()}
            f['cam']=blend(fa['cam'],fb['cam'],u)
        for k,track in tracks.items():
            r0,r1=source_rows[k][a],source_rows[k][b]
            r=deepcopy(r0)
            if fa['cut']==fb['cut'] and r0['actor']['vis']==r1['actor']['vis']:
                r['actor']=pose(r0['actor'],r1['actor'],u)
                r['scale']=blend(r0['scale'],r1['scale'],u)
            f['actors'][track['actor']]=r['actor'];rows[k].append(r)
        new.append(f)
    for k,t in tracks.items():
        t['branches']['fallback']=rows[k]
        t['branches']['restore_if_verified']=rows[k]
    data['frames']=new
    # Keep authored effects/foley on the action after retiming. Drop omitted events.
    for key in ('events','effects'):
        updated=[]
        for event in data.get(key, []):
            source_frame=event['t']*24
            j=min(range(n),key=lambda i:abs(mapping[i]-source_frame))
            if abs(mapping[j]-source_frame)<=1.5:
                item=deepcopy(event); item['t']=j/24; updated.append(item)
        data[key]=updated
    return new


def repair_timing(data, beat):
    # Maintain the original 288/214 frame durations and 24 fps.
    if beat=='B01':
        return remap(data,[(1,36,1,69),(37,52,70,85),(53,96,86,145),(97,204,146,204),(205,288,205,288)])
    if beat=='B10':
        # Both cuts begin with an already detached shadow, then restore.
        # No new lamp outage or detach inside the rescue montage.
        frames=remap(data,[(1,45,41,64),(46,57,65,76),(58,107,77,107),
                           (108,152,148,171),(153,164,172,183),(165,214,184,214)])
        # Second location starts dark, rather than creating a new outage at the cut.
        for f in frames[:107]:
            f['rc1_effect_cues']['street_lamps']['lantern_glass.020']['on']=False
        return frames
    return data['frames']


def center(fr, names):
    points=[fr['actors'][k]['loc'] for k in names if fr['actors'][k]['vis']]
    return [sum(p[j] for p in points)/len(points) for j in range(3)]


def camera(fr, names, offset, fov, lift=3.):
    p=center(fr,names); target=[p[0],p[1],p[2]+lift]
    fr['cam'].update(pos=[target[j]+offset[j] for j in range(3)],target=target,fov=fov,roll=0,sx=0,sy=0)


def repair_staging(data,beat):
    frames=data['frames']
    if beat=='B01':
        for i,f in enumerate(frames,1):
            # The pre-existing road-side lane shift is applied first. Keep a
            # wider opening with lamp context, then a stable two-subject view.
            if i<=36:
                camera(f,['resident'],[16.-2.*ease((i-1)/35),-8.,6.],61.,4.5)
            elif i<=96:
                camera(f,['resident','resident_shadow'],[12.,-9.,3.],57.,3.2)
            elif i<=204:
                camera(f,['resident','resident_shadow'],[13.,-7.,3.5],58.,3.2)
            else:
                camera(f,['resident','resident_shadow'],[14.,-8.,4.],60.,3.5)
    elif beat=='B09':
        # Separate waiting lane from the illuminated lane. Enter one at a time
        # before each authored return; use the authored pose and shadow track.
        # Keep offsets modest, on the road side, rather than delete city props.
        paths=[('red',88,100,96,122,8.),('resident',159,174,187,218,8.),('helper',176,195,208,242,10.)]
        old={owner:[deepcopy(f['actors'][owner]) for f in frames] for owner,*_ in paths}
        for i,f in enumerate(frames,1):
            for owner,a,b,start,finish,shift in paths:
                if i<start:
                    p=i-1 if i<a else max(0,a-25)+((i-a)%max(1,min(24,a-1)))
                    p=min(p,a-2)
                elif i<=finish:
                    p=a-1+(b-a)*(i-start)/(finish-start)
                else:
                    continue
                j=int(p); u=p-j; source=old[owner]
                candidate=pose(source[j],source[min(j+1,len(source)-1)],u)
                dx=-shift*(1.-ease((i-start)/(finish-start)))
                candidate['loc'][0]+=dx
                if start<=i<=finish:
                    progress=(i-start)/(finish-start)
                    weight=min(ease(progress/.18),ease((1-progress)/.18))
                    direction=atan2(-shift,source[b-1]['loc'][1]-source[a-1]['loc'][1])
                    candidate['yaw']+=((direction-candidate['yaw']+pi)%(2*pi)-pi)*weight
                # Do not move the actor forward in the lane until their approach.
                if i<start:
                    candidate['loc'][1]=source[a-2]['loc'][1]
                previous=f['actors'][owner]['loc']
                delta=[candidate['loc'][k]-previous[k] for k in range(2)]
                f['actors'][owner]=candidate
                for k in range(2): f['actors'][owner+'_shadow']['loc'][k]+=delta[k]
            if i<=46:
                camera(f,['red','resident','helper'],[-29.,-4.,9.],66.,3.4)
            elif i<=84:
                camera(f,['red','red_shadow','jax'],[-19.,-3.,7.],63.,3.3)
            elif i<=154:
                camera(f,['red','red_shadow'],[-13.,-8.,3.5],60.,3.1)
            elif i<=218:
                camera(f,['resident','resident_shadow','red'],[-17.,-5.,5.],63.,3.3)
            elif i<=254:
                camera(f,['helper','helper_shadow','resident'],[-17.,-6.,5.],63.,3.3)
            else:
                camera(f,['red','resident','helper','jax','dad'],[-25.,-4.,8.],65.,3.2)
        # Keep foley events attached to each retimed approach.
        for event in data.get('events', []):
            for owner,a,b,start,finish,shift in paths:
                if event.get('actor')==owner and a-1<=event['t']*24<=b-1:
                    event['t']=(start-1+(event['t']*24-(a-1))*(finish-start)/(b-a))/24
        for effect in data.get('effects', []):
            if effect.get('kind')=='dust':
                source_frame=effect['t']*24
                if 87<=source_frame<=99:
                    j=round(95+(source_frame-87)*26/12)
                    effect['t']=j/24
                    effect['pos']=frames[j]['actors']['red']['loc'][:]
    elif beat=='B10':
        for i,f in enumerate(frames,1):
            if i<=107:
                camera(f,['resident','resident_shadow'],[14.,-8.,5.],60.,3.4)
            # At site 020 preserve the already repaired camera path, remapped
            # with its original cut IDs, because the red vehicle is visible.

    if beat in {'B01','B10'}:
        for effect in data.get('effects', []):
            if 'pos' in effect:
                effect['pos'][0]+=7.5
    # Explicitly synchronize the chosen branch after pose/staging changes.
    for track in data.get('rc1_conditional_shadow_tracks', {}).values():
        rows=track['branches']['restore_if_verified']
        for f,row in zip(frames,rows,strict=True):
            row['actor']=deepcopy(f['actors'][track['actor']])
        track['branches']['fallback']=deepcopy(rows)
    assert all(isfinite(v) for f in frames for v in f['cam']['pos']+f['cam']['target'])


# A fixed candidate headlight aim (real paired native origins remain unchanged).
B09_HEADLIGHT_TARGET=(369.,-246.,4.1)
B09_HEADLIGHT_CONE=24
B09_HEADLIGHT_POWER=5000
