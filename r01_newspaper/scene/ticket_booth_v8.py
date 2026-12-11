"""Barred red ticket window and pale station paving observed at 89.8--92.6s."""
import bpy
import sets as S
from mathutils import Vector


def _station_blossom_landscape(R):
    """Reconstructed block-canopy landscape, observed behind the parked bus.

    This is scene architecture/landscaping, not an acquired exact tree asset.
    It follows the same adapter-only construction convention as native R.tree.
    """
    bark=R.wood('station_angular_tree_bark_v8','#392d34','#66505b')
    def branch(a,b,width):
        a,b=Vector(a),Vector(b)
        ob=R.box('station_pink_tree_branch_v8',tuple((a+b)/2),
                 (width,width,(b-a).length),bark,bevel=.015)
        ob.rotation_euler=(b-a).to_track_quat('Z','Y').to_euler()
    for x,y in [(-22.5,.2),(-24.0,5.3),(-23.2,9.0)]:
        branch((x,y,0),(x+.5,y+.25,8.6),.55)
        branch((x+.5,y+.25,8.6),(x+1.6,y-1.1,13.3),.36)
        branch((x+.5,y+.25,8.6),(x-.4,y+1.6,13.8),.32)
    for i,(x,y,z,sx,sy,sz,rz) in enumerate([
            (-21.4,-1.8,12.4,5.5,5.6,5.7,-7),
            (-24.0, 1.4,14.9,5.8,6.4,5.0, 8),
            (-21.6, 4.5,13.9,5.2,6.0,5.6,-6),
            (-24.4, 8.0,15.1,5.4,6.1,5.8, 6),
            (-22.6,11.2,14.1,5.3,5.8,5.6,-8)]):
        ma=R.noise('station_pink_canopy_v8_%d'%(i%3),
                   ['#9f5b89','#ae719c','#b1759e'][i%3],
                   ['#ce8db7','#d9a0c6','#c68aaf'][i%3],4,.89,.055)
        R.box('station_pink_block_canopy_v8',(x,y,z),(sx,sy,sz),ma,bevel=.015,
              rot=(0,(-1 if i%2 else 1)*5,rz))


def build(R,data):
    action=data['r01'].get('source_action')
    if action=='ticket_show':
        pale=R.paving('ticket_station_white_tiles_v8')
        for n in pale.node_tree.nodes:
            if n.type=='TEX_BRICK':
                n.inputs['Color1'].default_value=S.hexcol('#dce3eb')
                n.inputs['Color2'].default_value=S.hexcol('#f2f3f4')
                n.inputs['Mortar'].default_value=S.hexcol('#9fa8ae')
                n.inputs['Scale'].default_value=.36
                n.inputs['Mortar Size'].default_value=.012
        R.box('ticket_station_white_paving_v8',(7.3,0,-.015),(8,55,.08),pale,bevel=0)
        _station_blossom_landscape(R)
        return
    if action!='ticket_buy':return
    red=R.wood('ticket_booth_red_wood_v8','#6d1019','#ad1e27')
    dark=R.wood('ticket_booth_inside_wood_v8','#2d1d16','#60402d')
    black=R.material('ticket_booth_black_bars_v8','#080a0b',.44)
    # Architecture is reconstructed from the observed barred red facade. The
    # source window's lower service opening remains available to both hands.
    R.box('ticket_booth_back_v8',(.1,-9.5,4.1),(7.1,.34,8.2),dark,bevel=.01)
    for x in (-2.2,2.65):
        R.box('ticket_booth_sidewall_v8',(x,-7.95,4.1),(.38,3.2,8.2),dark,bevel=.01)
        R.box('ticket_booth_red_post_v8',(x,-6.25,4.1),(.48,.55,8.2),red,bevel=.025)
    for z,h in [(2.18,.30),(3.62,.22),(7.65,.38)]:
        R.box('ticket_booth_red_crossbeam_v8',(.225,-6.25,z),(5.05,.55,h),red,bevel=.025)
    R.box('ticket_booth_lower_front_v8',(.225,-6.43,1.0),(4.7,.22,2.0),dark,bevel=.01)
    R.box('ticket_booth_counter_v8',(.225,-6.08,2.22),(5.15,1.25,.18),red,bevel=.03)
    for i,x in enumerate([-1.70,-1.00,-.30,.40,1.10,1.80]):
        R.box('ticket_window_black_bar_%02d_v8'%i,(x,-6.12,5.62),(.12,.13,4.02),black,bevel=.015)
    # Left and right upper return windows carry the same narrow black grille.
    for side in (-2.2,2.65):
        for y in (-6.8,-7.5,-8.2):
            R.box('ticket_booth_side_grille_v8',(side,y,5.62),(.12,.12,4.02),black,bevel=.012)


def style_seller(R,rig,actor_name,data):
    if actor_name!='seller' or data['r01'].get('source_action')!='ticket_buy':return False
    import repair_exterior_sets as E
    before=set(bpy.data.objects)
    E.remove_native_accessories(rig)
    from acquired_hair_v8 import attach
    hair=attach(rig,'ticket_seller_acquired_grey_hair_v8','#b6b8b5',height_scale=.95)
    hair.location=(0,-.035,.03)
    E.set_head_skin(rig,'#d8bb76')
    for name,ob in rig['parts'].items():
        if name=='Head':continue
        ma=(E.sleeve_material('ticket_seller_sleeve_v8','#24282a',skin='#d8bb76')
            if 'Arm' in name else R.material('ticket_seller_cloth_v8','#24282a',.82))
        ob.data.materials.clear();ob.data.materials.append(ma)
    # Reuse the acquired combed-hair mesh. Flat costume panels follow the
    # original rig's clothing convention.
    torso=rig['parts']['Torso'];shirt=R.material('ticket_seller_shirt_v8','#a8a6a0',.83)
    R.mesh('ticket_seller_shirt_panel_v8',[(-.35,.515,.98),(.35,.515,.98),(.22,.525,-.98),(-.22,.525,-.98)],[(0,1,2,3)],shirt,parent=torso)
    R.STATE['actor_additions'][actor_name]=list(set(bpy.data.objects)-before)
    return True
