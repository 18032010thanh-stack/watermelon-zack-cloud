"""F4462-only physical layout for the source's tall, settled dam view.

The source's small crest figures over a tall wall cannot be obtained by merely
cropping the shorter18-unit layout. This shot re-courses existing masonry and
raises the crest by17.3 units. Native actors remain scale1. The actual wheel,
railings, lamps, and walkway move together; no renderer or shared material is
changed. Existing connected water meshes settle into a short fall and pool.
"""
import math
import bpy
from mathutils import Vector

CREST_RISE=17.3
CREST_TOP=18.1+CREST_RISE
WHEEL_RISE=19.293101283
WHEEL_Y=1.517153310
WHEEL_SCALE=1.182238380


def _copy_course(ob,dz,index):
    copy=ob.copy();copy.data=ob.data.copy()
    copy.name='wet_lookup_course_'+str(index)+'_'+ob.name
    bpy.context.scene.collection.objects.link(copy)
    copy.location.z+=dz
    copy['r01_geometry_origin']='Existing rounded dam masonry, original topology/UV, repeated upper course'
    return copy


def build(R,data):
    if data.get('r01',{}).get('source_action')!='wet_look_up':return
    R.STATE['wet_lookup_v8']=True
    # The source has a continuous crest, not the old projecting observation
    # shelf. That overhang blocks the boy's torso from this low camera.
    ledge=bpy.data.objects.get('crest_observation_ledge')
    if ledge is not None:bpy.data.objects.remove(ledge,do_unlink=True)
    original=list(bpy.data.objects)
    # Keep the openings and lower courses at their original physical heights.
    # Extend the solid upper header/pier cores, then reuse the actual rounded
    # upper-course meshes three times instead of stretching them into pillars.
    for ob in original:
        name=ob.name
        if name.startswith(('dam_side_pier_v7','dam_outlet_header','side_outlet_header_v7')):
            ob.dimensions.z+=CREST_RISE;ob.location.z+=CREST_RISE/2
        if ((name.startswith('dam_facing_fractured_rock') and ob.location.z>14)
                or name.startswith('outlet_header_fractured_rock')):
            for i in range(1,4):_copy_course(ob,CREST_RISE*i/3,i)
        if name.startswith(('dam_walkway','crest_observation_ledge','railing','rail_post')):
            ob.location.z+=CREST_RISE
        if name=='dam_walkway':
            # Supported front-edge stance: the existing slab extends to y-1.6,
            # and the actual toes end at y-1.5, ahead of the rounded masonry.
            ob.dimensions.y+=1.6;ob.location.y-=.8
        if name.startswith('model_15077974482') and abs(ob.location.z-18)<.1:
            ob.location.z+=CREST_RISE
        if name.startswith(('far_cliff','near_rock_wall','cliff_grass_cap')):
            ob.location.z*=1.8;ob.scale.z*=1.8
        if name.startswith(('valve_axle','valve_bearing','valve_rusted_backplate_v7')):
            ob.location.y+=WHEEL_Y-4.7
            ob.location.z+=WHEEL_RISE+3.2*(WHEEL_SCALE-1)
            if name.startswith('valve_rusted_backplate_v7'):ob.scale*=WHEEL_SCALE
        if name=='valve_pedestal':
            rise=3.2*(WHEEL_SCALE-1)+WHEEL_RISE-CREST_RISE
            ob.location.y+=WHEEL_Y-4.7;ob.location.z+=CREST_RISE+rise/2
            ob.dimensions.z+=rise
    wheel=R.STATE['wheel'];wheel.location.y=WHEEL_Y
    wheel.location.z+=WHEEL_RISE+3.2*(WHEEL_SCALE-1)
    wheel.scale=(WHEEL_SCALE,)*3
    # Reuse the existing stair route as a rising diagonal on the source's left.
    # All treads and their supporting columns remain real geometry.
    height=(18+CREST_RISE)/18
    for ob in original:
        if ob.name.startswith(('dam_access_step','dam_stair_landing','stair_post')):
            ob.location.x=ob.location.x-12-18+.70*(-ob.location.y-7.5)
            ob.location.z*=height;ob.scale.z*=height
        elif ob.name.startswith('stair_handrail') and ob.type=='CURVE':
            for spline in ob.data.splines:
                for p in spline.points:
                    x,y,z,w=p.co;p.co=(x-12-18+.70*(-y-7.5),y,z*height,w)
    # Refit the original supporting beds to the same short falls used below.
    for ob in original:
        if ob.name.startswith('side_outlet_channel_bed_v7'):
            side=-1 if sum(v.co.x for v in ob.data.vertices)<0 else 1
            for j in range(25):
                u=j/24
                for k in range(7):
                    v=2*k/6-1
                    ob.data.vertices[j*7+k].co=_fall(side,u,v,bed=True)
        elif ob.name=='spillway_stone_channel':
            for j in range(31):
                u=j/30
                for k in range(13):
                    v=2*k/12-1
                    ob.data.vertices[j*13+k].co=_main_fall(u,v,bed=True)
    R.STATE['wet_lookup_layout_note']='F4462 only: existing upper masonry re-coursed; crest raised; unchanged native actor scale; short falls enter settled pool'


def _fall(side,u,v,bed=False,t=0):
    z=.34+5.12*(1-u)**.90+.035*math.sin(u*23+v*4+t*3)
    return (side*14+v*(1.4+.6*u),-1.0-3.6*u,z-(.35 if bed else 0))


def _main_fall(u,v,bed=False,t=0):
    z=.34+5.12*(1-u)**1.05+.04*math.sin(u*27+v*5+t*3)
    return (v*(3.2+1.8*u),-1.0-4.5*u,z-(.4 if bed else 0))


def _wet_cast(R):
    rigs=R.STATE.get('rigs',{})
    if not rigs or R.STATE.get('wet_lookup_cast_v8'):return
    import repair_exterior_sets as E
    baker=rigs.get('baker')
    if baker:
        shirt=E.sleeve_material('wet_baker_shirt_v8','#71818e',skin='#d5c0a0')
        for name,ob in baker['parts'].items():
            if name=='Head':continue
            if name=='Torso' or 'Arm' in name:
                ob.data.materials.clear();ob.data.materials.append(shirt if 'Arm' in name else R.material('wet_baker_torso_v8','#71818e',.33))
        E.set_head_skin(baker,'#d5c0a0')
        for ob in baker['root'].children_recursive:
            if ob.type=='MESH' and ob.name.startswith(('apron','apron_strap','apron_pocket')):
                ob.data.materials.clear();ob.data.materials.append(R.material('wet_baker_black_apron_v8','#161c24',.31))
    leader=rigs.get('leader')
    if leader:
        for ob in leader['parts']['Head'].children_recursive:
            if ob.type!='MESH' or not ob.name.startswith('mayor_acquired_silver_combed_hair'):continue
            # Existing side-lock vertices droop when wet; the central fringe
            # remains above the eyes. Original acquired topology/UV retained.
            for v in ob.data.vertices:
                if abs(v.co.x)>.49 and v.co.z<.28:
                    v.co.z=.28+(v.co.z-.28)*2.05
            ob.data.normals_split_custom_set_from_vertices([(0,0,0)]*len(ob.data.vertices))
            ob['wet_fit']='Existing acquired side locks drooped; no extra hair geometry'
            for ma in ob.data.materials:
                if not ma.use_nodes:continue
                nt=ma.node_tree;bs=nt.nodes['Principled BSDF']
                src=bs.inputs['Base Color'].links[0].from_socket
                cool=nt.nodes.new('ShaderNodeMixRGB');cool.blend_type='MULTIPLY'
                cool.inputs[0].default_value=.70;cool.inputs[2].default_value=(.55,.65,.80,1)
                nt.links.new(src,cool.inputs[1]);nt.links.new(cool.outputs[0],bs.inputs['Base Color'])
                bs.inputs['Roughness'].default_value=.17
                if 'Coat Weight' in bs.inputs:bs.inputs['Coat Weight'].default_value=.38
    for name in ('leader','baker'):
        if name not in rigs:continue
        for ma in rigs[name]['parts']['Head'].data.materials:
            if ma.use_nodes:
                bs=ma.node_tree.nodes.get('Principled BSDF')
                bs.inputs['Roughness'].default_value=.30
                if 'Coat Weight' in bs.inputs:bs.inputs['Coat Weight'].default_value=.20
    R.STATE['wet_lookup_cast_v8']=True


def update(R,t,data):
    if not R.STATE.get('wet_lookup_v8') or data.get('r01',{}).get('source_action')!='wet_look_up':return
    # Every update uses absolute u/t; out-of-order shards get the same mesh.
    for ob,side,n,m in R.STATE.get('side_outlet_flow_v7',[]):
        for layer in range(2):
            for j in range(n):
                for k in range(m):
                    x,y,z=_fall(side,j/(n-1),2*k/(m-1)-1,t=t)
                    ob.data.vertices[layer*n*m+j*m+k].co=(x,y,z-(.20 if layer else 0))
        ob.data.update()
    ob=R.STATE['flow'];n,m=R.STATE['flow_grid']
    for layer in range(2):
        for j in range(n):
            for k in range(m):
                x,y,z=_main_fall(j/(n-1),2*k/(m-1)-1,t=t)
                # The existing main flow's parent contributes y=-1.
                ob.data.vertices[layer*n*m+j*m+k].co=(x,y+1,z-(.22 if layer else 0))
    ob.data.update()
    for foam,phase,v in R.STATE.get('foam',[]):
        x,y,z=_main_fall((phase+t*.22)%1,v,t=t)
        foam.location=(x,y+1,z+.025);foam.hide_render=phase>.45
    pool=R.STATE['flood'];pool.location=(0,-31,.18);pool.scale=(1,30/26,1)
    bs=pool.data.materials[0].node_tree.nodes['Principled BSDF'];bs.inputs['Alpha'].default_value=.76
    R.STATE['flow_material'].node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value=.58
    _wet_cast(R)
