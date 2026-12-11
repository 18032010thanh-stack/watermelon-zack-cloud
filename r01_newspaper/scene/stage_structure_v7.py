"""Open festival-stage architecture observed in the source aerial and insert.

The stage is a story-specific construction. Furniture, lights and small props
are imported separately; this module only makes its structural members.
"""
def build(R,sx,sy,timber,steel):
    frame=R.material('stage_truss_silver_v7','#c0c8cd',.38)
    frame.node_tree.nodes['Principled BSDF'].inputs['Metallic'].default_value=.65
    back=R.wood('stage_weathered_back_v7','#585b57','#9a9990')
    for node in back.node_tree.nodes:
        if node.bl_idname=='ShaderNodeVectorMath' and node.operation=='MULTIPLY':
            node.inputs[1].default_value=(.14,4,3.2)
    # A shallow plank wall stands immediately behind the hanging curtains.
    # The old roof and front posts hid both the action and the source banner.
    for row in range(9):
        z=2.0+(row+.5)*.88
        R.box('stage_back_center_plank_v7',(sx,sy+.15,z),(12.7,.30,.855),back,bevel=.015)
        for side in (-1,1):
            R.box('stage_back_side_plank_v7',(sx+side*7.425,sy+.15,z),(2.15,.30,.855),timber,bevel=.015)
    def rod(name,p,q,r=.055):
        return R.curve(name,[p,q],r,frame)
    # Square open truss: three visible planes, no solid slab across the top.
    z0,z1=10.22,10.95
    y0,y1=sy-.70,sy+.03
    x0,x1=sx-8.45,sx+8.45
    for y in (y0,y1):
        for z in (z0,z1):rod('stage_truss_top_chord_v7',(x0,y,z),(x1,y,z),.065)
    cells=18
    for j in range(cells):
        xa=x0+(x1-x0)*j/cells;xb=x0+(x1-x0)*(j+1)/cells
        for y in (y0,y1):
            rod('stage_truss_top_diagonal_v7',(xa,y,z0),(xb,y,z1))
            rod('stage_truss_top_diagonal_v7',(xa,y,z1),(xb,y,z0))
        rod('stage_truss_top_cross_v7',(xa,y0,z1),(xb,y1,z1))
    for xc in (x0+.36,x1-.36):
        xa,xb=xc-.36,xc+.36
        for x in (xa,xb):
            for y in (y0,y1):rod('stage_truss_leg_chord_v7',(x,y,2.03),(x,y,z1),.065)
        for j in range(9):
            za=2.03+(z1-2.03)*j/9;zb=2.03+(z1-2.03)*(j+1)/9
            rod('stage_truss_leg_cross_v7',(xa,y0,za),(xb,y0,zb))
            rod('stage_truss_leg_cross_v7',(xa,y0,zb),(xb,y0,za))
            rod('stage_truss_leg_side_v7',(xb,y0,za),(xb,y1,zb))
    R.box('stage_banner_support_v7',(sx,sy+.12,11.45),(.17,.17,1.1),steel,bevel=.02)
    return back
