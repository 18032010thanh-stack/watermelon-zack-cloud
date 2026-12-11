"""Sparse editable Blender animation with exact sampled-frame playback.

Cache transforms and binary mesh coordinates during procedural evaluation.
Finalization writes keys only at changes and preceding hold endpoints, and
reuses identical mesh poses. Visibility is keyed at capture by default to
coexist with shot code that explicitly hides actors outside captured intervals.
No images or external animation caches are required by the saved blend file.
"""
from array import array
import bpy

_FIELDS=('location','rotation_euler','rotation_quaternion','scale','hide_render','hide_viewport')


def _curves(action):
    if not action:return []
    curves=getattr(action,'fcurves',None)
    if curves is not None:return list(curves)
    return [curve for layer in getattr(action,'layers',[]) for strip in layer.strips for bag in getattr(strip,'channelbags',[]) for curve in bag.fcurves]


def _capture_visibility(rig,obj,frame,state):
    history=rig.setdefault('_visibility_history',{});cache=history.setdefault(obj.name,{})
    for field in ('hide_render','hide_viewport'):
        value=state[field];previous=cache.get(field);insert=[]
        if previous is None:insert=[(frame,value)]
        elif value!=previous[1] or frame!=previous[0]+1:
            if previous[2]!=previous[0]:insert.append((previous[0],previous[1]))
            insert.append((frame,value))
        for at,key_value in insert:
            setattr(obj,field,key_value);obj.keyframe_insert(data_path=field,frame=at)
        setattr(obj,field,value)
        cache[field]=(frame,value,frame if insert else previous[2])
        if insert:
            rig['_visibility_key_count']=rig.get('_visibility_key_count',0)+len(insert)
            for curve in _curves(obj.animation_data.action if obj.animation_data else None):
                if curve.data_path==field:
                    for point in curve.keyframe_points:point.interpolation='CONSTANT'
    rig['_visibility_prekeyed']=True


def capture_pose(rig,frame,visibility_immediate=True):
    frame=int(frame);pools=rig.setdefault('_mesh_pose_pool',{});mesh_state={}
    for obj in rig['deform_meshes']:
        values=array('f',[0.])*(len(obj.data.vertices)*3);obj.data.vertices.foreach_get('co',values);data=values.tobytes()
        pool=pools.setdefault(obj.name,{});mesh_state[obj.name]=pool.setdefault(data,data)
    rig.setdefault('pose_cache',{})[frame]=mesh_state
    states={};last=rig.setdefault('_transform_pose_pool',{})
    for obj in rig['objects']:
        state={field:(bool(getattr(obj,field)) if field.startswith('hide_') else tuple(getattr(obj,field))) for field in _FIELDS}
        state['rotation_mode']=obj.rotation_mode
        if visibility_immediate:_capture_visibility(rig,obj,frame,state)
        if state==last.get(obj.name):state=last[obj.name]
        else:last[obj.name]=state
        states[obj.name]=state
    rig.setdefault('transform_pose_cache',{})[frame]=states


def sparse_object_keys(frames,visibility_prekeyed=False):
    stats={'objects':0,'constant_channels':0,'animated_channels':0,'inserted_channel_keys':0}
    if not frames:return stats
    ordered=sorted(frames.items());names=sorted({name for frame,objects in ordered for name in objects})
    for name in names:
        obj=bpy.data.objects.get(name)
        if obj is None:raise RuntimeError('Cached object missing: '+name)
        observations=[(frame,objects[name]) for frame,objects in ordered if name in objects]
        modes={state['rotation_mode'] for frame,state in observations if 'rotation_mode' in state}
        if len(modes)>1:raise RuntimeError('Animated rotation_mode is unsupported: '+name)
        if modes:obj.rotation_mode=next(iter(modes))
        action=obj.animation_data.action if obj.animation_data else None;preexisting={fc.data_path for fc in _curves(action)}
        stats['objects']+=1
        for field in _FIELDS:
            sequence=[(frame,state[field]) for frame,state in observations if field in state]
            if not sequence:continue
            if visibility_prekeyed and field.startswith('hide_'):
                setattr(obj,field,sequence[-1][1]);continue
            # Only the active representation needs animation. Its companion
            # is restored as a fixed value without redundant keyframes.
            inactive=(field=='rotation_euler' and obj.rotation_mode=='QUATERNION') or (field=='rotation_quaternion' and obj.rotation_mode!='QUATERNION')
            same=all(value==sequence[0][1] for frame,value in sequence)
            if (same or inactive) and field not in preexisting:
                setattr(obj,field,sequence[-1][1]);stats['constant_channels']+=1;continue
            if field in preexisting:
                # Other shot code may have keyed hidden frames that were not
                # cached through this rig. Preserve those keys and explicitly
                # reinstate every sampled value in the intervals we own.
                keys=sequence
            else:
                keys=[sequence[0]];previous_frame,previous_value=sequence[0]
                for frame,value in sequence[1:]:
                    if value!=previous_value:
                        if keys[-1][0]!=previous_frame:keys.append((previous_frame,previous_value))
                        keys.append((frame,value))
                    previous_frame,previous_value=frame,value
            stats['animated_channels']+=1
            for frame,value in keys:
                setattr(obj,field,value);obj.keyframe_insert(data_path=field,frame=frame);stats['inserted_channel_keys']+=1
            setattr(obj,field,sequence[-1][1])
        action=obj.animation_data.action if obj.animation_data else None
        for fc in _curves(action):
            interpolation='CONSTANT' if fc.data_path.endswith(('hide_render','hide_viewport')) else 'LINEAR'
            for point in fc.keyframe_points:point.interpolation=interpolation
    return stats


def _as_bytes(value):
    if isinstance(value,bytes):return value
    if isinstance(value,array):return value.tobytes()
    return array('f',(number for vertex in value for number in vertex)).tobytes()


def _fill(key,data):
    values=array('f');values.frombytes(data);key.data.foreach_set('co',values)


def deduplicated_mesh_keys(rig):
    stats={'meshes':0,'observed_poses':0,'unique_poses':0,'shape_keys_written':0}
    frames=sorted(rig.get('pose_cache',{}).items())
    if not frames:return stats
    for obj in rig['deform_meshes']:
        samples=[(frame,_as_bytes(state[obj.name])) for frame,state in frames if obj.name in state]
        if not samples:continue
        unique={};data=[];first_frames=[];indices=[]
        for frame,values in samples:
            if values not in unique:unique[values]=len(data);data.append(values);first_frames.append(frame)
            indices.append((frame,unique[values]))
        if obj.data.shape_keys:obj.shape_key_clear()
        basis=obj.shape_key_add(name='Basis',from_mix=False);_fill(basis,data[0]);keys=[None]
        for values,first_frame in zip(data[1:],first_frames[1:]):
            key=obj.shape_key_add(name=f'Pose_{first_frame:06d}',from_mix=False);_fill(key,values);key.value=0.;keys.append(key)
        previous_frame,previous_index=indices[0]
        for frame,index in indices[1:]:
            if index!=previous_index:
                if previous_index:
                    key=keys[previous_index]
                    for at,value in ((previous_frame,1.),(frame,0.)):
                        key.value=value;key.keyframe_insert(data_path='value',frame=at)
                if index:
                    key=keys[index]
                    for at,value in ((previous_frame,0.),(frame,1.)):
                        key.value=value;key.keyframe_insert(data_path='value',frame=at)
            previous_frame,previous_index=frame,index
        for index,key in enumerate(keys):
            if key is not None:key.value=1. if index==previous_index else 0.
        for fc in _curves(obj.data.shape_keys.animation_data.action if obj.data.shape_keys.animation_data else None):
            for point in fc.keyframe_points:point.interpolation='LINEAR'
        stats['meshes']+=1;stats['observed_poses']+=len(samples);stats['unique_poses']+=len(data);stats['shape_keys_written']+=len(data)
    rig['pose_cache'].clear();rig.pop('_mesh_pose_pool',None);return stats


def finalize_pose(rig):
    transforms=sparse_object_keys(rig.pop('transform_pose_cache',{}),rig.pop('_visibility_prekeyed',False));meshes=deduplicated_mesh_keys(rig)
    transforms['visibility_keys_at_capture']=rig.pop('_visibility_key_count',0);rig.pop('_visibility_history',None)
    rig.pop('_transform_pose_pool',None);rig['bake_stats']={'transforms':transforms,'meshes':meshes};return rig['bake_stats']


def keyframe_samples(target,data_path,sequence,interpolation='LINEAR'):
    """Write a sampled scalar/vector RNA channel while preserving holds.

    Existing actions are retained. A fixed property without an existing
    channel requires no animation. Handles, camera optics, color-ramp entries,
    authored shape-key weights, and node sockets all use this same path.
    """
    sequence=sorted(sequence)
    if not sequence:return {'constant':0,'animated':0,'keys':0}
    owner=target.id_data
    action=owner.animation_data.action if getattr(owner,'animation_data',None) else None
    full_path=target.path_from_id(data_path)
    existing=any(fc.data_path==full_path for fc in _curves(action))
    same=all(value==sequence[0][1] for frame,value in sequence)
    if same and not existing:
        setattr(target,data_path,sequence[-1][1]);return {'constant':1,'animated':0,'keys':0}
    if existing:keys=sequence
    else:
        keys=[sequence[0]];previous_frame,previous_value=sequence[0]
        for frame,value in sequence[1:]:
            if value!=previous_value:
                if keys[-1][0]!=previous_frame:keys.append((previous_frame,previous_value))
                keys.append((frame,value))
            previous_frame,previous_value=frame,value
    for frame,value in keys:
        setattr(target,data_path,value);target.keyframe_insert(data_path=data_path,frame=frame)
    setattr(target,data_path,sequence[-1][1])
    action=owner.animation_data.action if getattr(owner,'animation_data',None) else None
    for fc in _curves(action):
        if fc.data_path==full_path:
            for point in fc.keyframe_points:point.interpolation=interpolation
    return {'constant':0,'animated':1,'keys':len(keys)}
