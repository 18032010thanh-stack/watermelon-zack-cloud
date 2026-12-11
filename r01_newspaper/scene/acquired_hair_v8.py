"""Attach a real public Roblox combed hair mesh using the frozen R6 importer."""
import json
import bpy
import r01_sets as R
import sets as S


def attach(rig,name='acquired_combed_hair_v8',color='#d2d2cb',height_scale=1.0,
           filename='white_combed_5163620561.json'):
    """Existing hair surface, original UVs/texture, optional shader tint.

    The selected asset is White Combed Hair 5163620561 by Homemade_Meal.
    Catalog provenance is preserved in assets/hair_v8; it is not a CC0 asset.
    Caller removes the previous accessory before attaching this one.
    """
    import rbx_import
    folder=R.STATE['project_root']/'r01_newspaper/assets/hair_v8'
    d=json.loads((folder/filename).read_text())
    ma=rbx_import.accessory_material(name,str(folder/d['texture']),d['tint'])
    if color:
        nt=ma.node_tree;bs=nt.nodes.get('Principled BSDF')
        tx=next(n for n in nt.nodes if n.type=='TEX_IMAGE')
        bw=nt.nodes.new('ShaderNodeRGBToBW');nt.links.new(tx.outputs['Color'],bw.inputs[0])
        ramp=nt.nodes.new('ShaderNodeValToRGB');c=S.hexcol(color)
        ramp.color_ramp.elements[0].color=tuple(v*.32 for v in c[:3])+(1,)
        ramp.color_ramp.elements[1].color=tuple(min(1,v*1.10) for v in c[:3])+(1,)
        nt.links.new(bw.outputs[0],ramp.inputs[0]);nt.links.new(ramp.outputs['Color'],bs.inputs['Base Color'])
        bs.inputs['Roughness'].default_value=.56
    ob=rbx_import.make_mesh(name,d,ma,rig['collection']);ob.parent=rig['parts']['Head']
    if height_scale!=1:
        for v in ob.data.vertices:v.co.z=.30+(v.co.z-.30)*height_scale
    ob['source_asset_id']=str(d['id']);ob['source_creator']='Homemade_Meal' if d['id']==5163620561 else 'Iordpierre'
    ob['source_catalog']='https://www.roblox.com/catalog/'+str(d['id'])
    ob['geometry_origin']='Acquired Roblox mesh; original topology and UVs; optional height fit'
    return ob


def high_bun(rig,name='acquired_high_bun_v8',color='#df0d20'):
    ob=attach(rig,name,color,filename='high_bun_15611615047.json')
    # Keep the acquired upper bun; fit the existing loose face strands above
    # the eyes. This source has a real high bun, not a rear knot moved upward.
    for v in ob.data.vertices:
        if v.co.z<.16 and v.co.y>.05:v.co.z=.16+(v.co.z-.16)*.12
        if v.co.z>.80:v.co.z=.80+(v.co.z-.80)*.85
    ob.location=(0,-.035,.02)
    return ob
