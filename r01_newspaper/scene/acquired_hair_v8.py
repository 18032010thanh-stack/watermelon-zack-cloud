"""Attach a real public Roblox combed hair mesh using the frozen R6 importer."""
import json
import bpy
import r01_sets as R
import sets as S


def attach(rig,name='acquired_combed_hair_v8',color='#d2d2cb',height_scale=1.0):
    """Existing hair surface, original UVs/texture, optional shader tint.

    The selected asset is White Combed Hair 5163620561 by Homemade_Meal.
    Catalog provenance is preserved in assets/hair_v8; it is not a CC0 asset.
    Caller removes the previous accessory before attaching this one.
    """
    import rbx_import
    folder=R.STATE['project_root']/'r01_newspaper/assets/hair_v8'
    d=json.loads((folder/'white_combed_5163620561.json').read_text())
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
    ob['source_asset_id']='5163620561';ob['source_creator']='Homemade_Meal'
    ob['source_catalog']='https://www.roblox.com/catalog/5163620561/White-Combed-Hair'
    ob['geometry_origin']='Acquired Roblox mesh; original topology and UVs; optional height fit'
    return ob
