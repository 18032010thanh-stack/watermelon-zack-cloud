"""Opening-only camera support and styling on existing acquired assets."""
import bpy,math
import r01_sets as R
import sets as S
import repair_exterior_sets as E


def _replace(o,ma):
    o.data.materials.clear();o.data.materials.append(ma)


def plaid(name,cloth='#487aa9',skin=False,red=False):
    ma=R.material(name,cloth,.79);nt=ma.node_tree;bs=nt.nodes.get('Principled BSDF')
    tc=nt.nodes.new('ShaderNodeTexCoord');sp=nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(tc.outputs['Generated'],sp.inputs[0])
    def band(socket,freq,width):
        a=nt.nodes.new('ShaderNodeMath');a.operation='MULTIPLY';a.inputs[1].default_value=freq;nt.links.new(socket,a.inputs[0])
        b=nt.nodes.new('ShaderNodeMath');b.operation='PINGPONG';b.inputs[1].default_value=1;nt.links.new(a.outputs[0],b.inputs[0])
        c=nt.nodes.new('ShaderNodeMath');c.operation='LESS_THAN';c.inputs[1].default_value=width;nt.links.new(b.outputs[0],c.inputs[0])
        return c.outputs[0]
    def mix(f,a,b):
        n=nt.nodes.new('ShaderNodeMixRGB');nt.links.new(f,n.inputs[0])
        for i,col in ((1,a),(2,b)):
            if isinstance(col,str):n.inputs[i].default_value=S.hexcol(col)
            else:nt.links.new(col,n.inputs[i])
        return n.outputs[0]
    color=mix(band(sp.outputs['X'],9,.40),cloth,'#172b4e' if not red else '#281116')
    color=mix(band(sp.outputs['Z'],12,.36),color,'#234573' if not red else '#381319')
    color=mix(band(sp.outputs['X'],27,.13),color,'#d7e4ea' if not red else '#8d111d')
    color=mix(band(sp.outputs['Z'],36,.14),color,'#d7e4ea' if not red else '#8d111d')
    if skin:color=mix(band(sp.outputs['Z'],1,.27),color,'#e4ba59')
    nt.links.new(color,bs.inputs['Base Color'])
    return ma


def denim(name,skin=False):
    ma=R.noise(name,'#6e9fb9','#b8ced7',13,.87,.04)
    if skin:
        nt=ma.node_tree;bs=nt.nodes.get('Principled BSDF');source=bs.inputs['Base Color'].links[0].from_socket
        tc=nt.nodes.new('ShaderNodeTexCoord');sp=nt.nodes.new('ShaderNodeSeparateXYZ')
        nt.links.new(tc.outputs['Generated'],sp.inputs[0])
        c=nt.nodes.new('ShaderNodeMath');c.operation='LESS_THAN';c.inputs[1].default_value=.24;nt.links.new(sp.outputs['Z'],c.inputs[0])
        m=nt.nodes.new('ShaderNodeMixRGB');nt.links.new(c.outputs[0],m.inputs[0]);nt.links.new(source,m.inputs[1]);m.inputs[2].default_value=S.hexcol('#e4ba59')
        nt.links.new(m.outputs[0],bs.inputs['Base Color'])
    return ma


def _bun(rig,color,name):
    from acquired_hair_v8 import high_bun
    return high_bun(rig,name,color)


def style_actor(rig,name,data):
    if data.get('r01',{}).get('proof')!='opening':return False
    if name not in ('reader_0','reader_1','reader_2','reader_3','reader_4','breakfast_0','breakfast_1'):return False
    before=set(bpy.data.objects);parts=rig['parts'];E.remove_native_accessories(rig)
    E.set_head_skin(rig,'#e4ba59')
    if name in ('breakfast_0','reader_3'):
        hair=_bun(rig,'#d60c17' if name=='breakfast_0' else '#111417',name+'_acquired_bun')
        if name=='breakfast_0':hair.scale=(.80,.87,.80)
    else:
        E.attach_native_accessory(rig,'ben','hair','#704125' if name in ('reader_2','breakfast_1') else '#14171c',name+'_acquired_soft_hair')
    for part,o in parts.items():
        if part=='Head':continue
        arm='Arm' in part;leg='Leg' in part
        if leg:ma=R.material(name+'_trousers','#d3d4ce' if name=='reader_3' else '#524131',.85)
        elif name=='breakfast_1':ma=plaid(name+'_'+part,'#83a8c3',skin=arm)
        elif name in ('reader_1','reader_2'):ma=denim(name+'_'+part,skin=arm)
        elif name=='reader_0':ma=plaid(name+'_'+part,'#d71c28',skin=arm,red=True)
        else:
            cloth='#155a39' if name=='breakfast_0' else '#faf8f0' if name=='reader_3' else '#347745'
            ma=E.sleeve_material(name+'_'+part,cloth,skin='#e4ba59') if arm else R.material(name+'_'+part,cloth,.8)
            if name=='breakfast_0' and part=='Right Arm':
                for node in ma.node_tree.nodes:
                    if node.bl_idname=='ShaderNodeMath' and node.operation=='LESS_THAN':
                        node.inputs[1].default_value=.42
        _replace(o,ma)
    R.STATE['actor_additions'][name]=[o for o in bpy.data.objects if o not in before]
    return True


def adjust_paper(name,root,front,back):
    if R.STATE.get('proof')!='opening':return
    if name=='hero':
        root.location.x=-1.10
        root.location.z-=.20
        front.scale.z=back.scale.z=1.27
    elif name=='breakfast_1':
        root.location=(-1.844782,1.123221,.985608)
        root.rotation_euler=tuple(math.radians(a)for a in (-51.98403,4.88614,2.40830))


def update_paper(frame):
    # The offset is observed in the overhead opening shot only. Later cuts
    # retain the original hand-to-paper relationship.
    if 'hero' not in R.STATE.get('paper_objects',{}):return
    root,front,back=R.STATE['paper_objects']['hero']
    root.location.x=-1.10 if frame<60 else 0
    root.location.z=1.20 if frame<60 else 1.40
    front.scale.z=back.scale.z=1.27 if frame<60 else 1


def dress_opening(interior):
    # Existing foliage and bench move the visible first-shot backdrop from a
    # blank house wall to the source's compact planted pavement edge.
    R.place('1353190583',(-1.3,12.4,0),scale=.70)
    R.place('14874085291',(4.0,13.2,0),scale=.75,yaw=180)
    # The acquired single plate retains actual food component topology. This
    # removes the unrelated checkered serving tray and spare drinks entirely.
    R.hide_tree(interior['breakfast_setting_dad'],True)
    R.hide_tree(interior['breakfast_setting_mom'],True)
    import breakfast_repair_v8
    R.STATE['opening_breakfast_plate']=breakfast_repair_v8.plate((1002.18613,4.12148,3.13))
    # Refit the room's existing curtain across the right of the picture window;
    # retain its original mesh/material and keep the greenery on the left.
    curtains=[o for o in interior['set_root'].children_recursive if o.type=='MESH' and o.name.startswith('home_curtain')]
    if curtains:
        curtain=min(curtains,key=lambda o:o.location.x)
        curtain.location.x=-4.70
        curtain.scale.x*=8.50
        # Subdivide the same architectural curtain surface into hanging folds.
        # The source's soft vertical cloth now replaces the open green window
        # across the right two thirds without inventing a refrigerator asset.
        import bmesh
        curtain.data=curtain.data.copy();bm=bmesh.new();bm.from_mesh(curtain.data)
        edges=[e for e in bm.edges if abs(e.verts[0].co.x-e.verts[1].co.x)>.1]
        bmesh.ops.subdivide_edges(bm,edges=edges,cuts=55,use_grid_fill=True)
        for v in bm.verts:
            x=v.co.x*curtain.scale.x
            v.co.y+=.105*math.cos(x*2*math.pi/.85)
        bm.to_mesh(curtain.data);bm.free()
        curtain['opening_window_dressing_v8']='Existing beige curtain fitted and folded; no new furniture asset.'
