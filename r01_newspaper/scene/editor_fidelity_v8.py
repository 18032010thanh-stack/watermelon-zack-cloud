"""Fitting of acquired editor accessories and small sewn vest details.

Hair remains Roblox catalog 5163620561 (Homemade_Meal); both facial-hair
surfaces retain the author's GrayOfficerStache 86095903432829 topology/UVs.
The lower copy is fitted into the source's U beard. No prop is substituted by
an invented object. Lapels, shirt, bow and badge are thin garment surfaces.
"""
import math
import bmesh


def fit_head_and_vest(R, rig, hair, moustache, beard):
    # Sweep the acquired front locks back above the forehead. Keep every
    # source vertex/face and its UV, including the side locks and back hair.
    for v in hair.data.vertices:
        x,y,z=v.co
        front=max(0.0,min(1.0,(y-.02)/.66))
        crown=max(0.0,min(1.0,(z-.10)/.52))
        v.co.y=(y-.19*front*crown)*1.20
        v.co.z+=.13*front*crown
    hair.location=(0,-.035,.015)
    hair['geometry_origin']='Acquired combed hair; retained topology/UV; front locks swept back and lifted'

    # The importer maps source (x,y,z) to Blender (x,-z,y). The original
    # stache's Blender z range is [-.25113,-.01687]. Its prior -.20 offset
    # covered the mouth. The rendered author's large-eye talk face starts its
    # mouth near z=-.214. The thin upper copy now ends above that boundary.
    for v in moustache.data.vertices:
        x,y,z=v.co
        v.co=(x*1.30,.54+(y-.51824)*.70,z*.20-.16)
    moustache.location=(0,0,0)
    moustache['source_asset_id']='86095903432829'
    moustache['geometry_origin']='Author acquired GrayOfficerStache; original topology and UV; thin upper moustache fit'

    # Invert the existing drooping contour into a U under the talking mouth.
    # The retained inner tuft becomes the small central goatee stem. Every
    # beard point remains below z=-.36; the native talking mouth ends at -.342.
    for v in beard.data.vertices:
        x,y,z=v.co
        stem=.17*max(0.0,1.0-abs(x)/.055)**1.5
        v.co=(x*1.30,.54+(y-.51824)*.75,-z*.85-.67+stem)
    bm=bmesh.new();bm.from_mesh(beard.data)
    bmesh.ops.reverse_faces(bm,faces=list(bm.faces));bm.to_mesh(beard.data);bm.free()
    beard['source_asset_id']='86095903432829'
    beard['geometry_origin']='Author acquired GrayOfficerStache; original topology and UV; inverted lower U beard with fitted inner tuft'
    for ob in (hair,moustache,beard):
        ob.data.normals_split_custom_set_from_vertices([(0,0,0)]*len(ob.data.vertices))
        ob.data.update()

    torso=rig['parts']['Torso']
    brown=R.material('editor_v8_vest_surface','#4e2e20',.75)
    seam=R.material('editor_v8_lapel_edge','#43291e',.78)
    lapel=R.material('editor_v8_lapel_cloth','#543223',.75)
    cream=R.material('editor_v8_shirt','#e8dec4',.75)
    bowmat=R.material('editor_v8_bow_cloth','#332b23',.78)
    gold=R.material('editor_v8_sewn_badge','#d9c9a5',.72)
    trousers=R.material('editor_v8_trouser_cloth','#908c80',.78)
    sole=R.material('editor_v8_boot_soles','#171813',.66)
    # Retain the actual R6 leg mesh. Its local bottom polygons become the
    # forward boot soles when seated at 90 degrees; upper cloth stays grey.
    for pname in ('Left Leg','Right Leg'):
        leg=rig['parts'][pname];leg.data.materials.clear()
        leg.data.materials.append(trousers);leg.data.materials.append(sole)
        for poly in leg.data.polygons:
            poly.material_index=1 if all(leg.data.vertices[i].co.z<-.88 for i in poly.vertices) else 0

    def cloth(name,pts,mat,y=.625):
        verts=[(x,y,z) for x,z in pts]
        # XZ clockwise gives a front-facing +Y normal.
        area=sum(pts[i][0]*pts[(i+1)%len(pts)][1]-pts[(i+1)%len(pts)][0]*pts[i][1] for i in range(len(pts)))
        face=tuple(reversed(range(len(verts)))) if area>0 else tuple(range(len(verts)))
        ob=R.mesh(name,verts,[face],mat,parent=torso)
        ob['geometry_origin']='Thin fitted garment surface on native torso'
        return ob

    # This facing covers the old broad V and large triangular bow. The
    # native torso, sleeves, and retained upper two button pairs are intact.
    cloth('editor_v8_upper_vest_facing',[(-.82,.30),(.82,.30),(.82,1.0),(-.82,1.0)],brown,.617)
    cloth('editor_v8_shirt_insert',[(-.24,.89),(.24,.89),(0,.37)],cream,.630)
    for side in (-1,1):
        cloth('editor_v8_lapel_'+str(side),[(side*.69,1.0),(side*.25,.87),(0,.30),(side*.10,.11),(side*.79,.78)],lapel,.626)
        cloth('editor_v8_lapel_seam_'+str(side),[(side*.69,.99),(side*.66,.99),(side*.08,.10),(side*.10,.10)],seam,.634)
        cloth('editor_v8_bow_wing_'+str(side),[(0,.83),(side*.19,.90),(side*.20,.75),(side*.04,.77)],bowmat,.650)
        # Source has two visible button rows; the lower third row was extra.
        x=side*.28
        cloth('editor_v8_lower_button_facing_'+str(side),[(x-.065,-.78),(x+.065,-.78),(x+.065,-.62),(x-.065,-.62)],brown,.620)
    cloth('editor_v8_bow_center',[(-.055,.76),(.055,.76),(.055,.88),(-.055,.88)],bowmat,.658)
    cloth('editor_v8_shirt_stud',[(0,.60),(.024,.57),(0,.54),(-.024,.57)],bowmat,.650)
    # A flat six-point cloth badge, positioned on the source's left breast.
    pts=[]
    for i in range(12):
        a=math.pi/2+i*math.pi/6;r=.155 if i%2==0 else .087
        pts.append((-.64+r*math.cos(a),.22+r*math.sin(a)))
    cloth('editor_v8_sewn_sheriff_badge',pts,gold,.642)
