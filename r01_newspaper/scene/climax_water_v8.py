"""Absolute-time downstream basin and broad flood front for climax proof only.

Custom closed water volumes are story VFX. The source video is never sampled
as renderable content. Existing acquired Kenney masks remain the fire/smoke
source; no reference asset identity or fluid-simulation equivalence is claimed.
"""
import math


def clamp(x):return max(0.,min(1.,x))
def smooth(x):x=clamp(x);return x*x*(3-2*x)
def edge_lag(x):return 12*min(1.3,abs(x)/26)**1.6

def front_y(t):
    # Source local151 begins the frontal cut; the front crosses the stage by
    # local160, the crowd by170, foreground by180, and exits the view by190.
    keys=((3.62,-1.0),(4.17,-8.0),(4.98,-23.0),(5.30,-32.5),
          (5.6333,-48.0),(5.9667,-70.0),(6.30,-101.0))
    if t<=keys[0][0]:return keys[0][1]
    for (a,x),(b,y) in zip(keys,keys[1:]):
        if t<=b:return x+(y-x)*(t-a)/(b-a)
    return keys[-1][1]


def _material(R,name,color,alpha=.5,transmission=.32,roughness=.16):
    import sets as S
    ma=R.material(name,color,roughness);ma.surface_render_method='DITHERED'
    bs=ma.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Alpha'].default_value=alpha;bs.inputs['Metallic'].default_value=0
    bs.inputs['Transmission Weight'].default_value=transmission
    bs.inputs['IOR'].default_value=1.333;bs.inputs['Coat Weight'].default_value=.18
    ma['climax_scope_v8']='proof only; reconstructed water volume'
    return ma


def _basin(R,water):
    # Broad irregular downstream basin in the reference, below the wall and
    # behind the stage. It replaces the old three narrow converging channels.
    edge=[(-20,-2.5),(-24,-5),(-25,-10),(-24,-15),(-18,-18.5),
          (-7,-19.4),(7,-19.0),(20,-18.3),(25,-14.0),(26,-8.5),(23,-3.2),(15,-2.0)]
    verts=[(x*.90+.35,-2+(y+2)*.90,.42) for x,y in edge]+[(x*.90+.35,-2+(y+2)*.90,-.12) for x,y in edge]
    n=len(edge);faces=[tuple(range(n)),tuple(range(n,2*n))[::-1]]
    for i in range(n):j=(i+1)%n;faces.append((i,j,n+j,n+i))
    ob=R.mesh('climax_downstream_basin_v8',verts,faces,water)
    return ob


def _wave_geometry():
    from water_surge_v7 import _profile
    profile=_profile();n=73;m=len(profile);verts=[];faces=[]
    for i in range(n):
        x=-33+66*i/(n-1);v=x/33
        envelope=max(.035,1-v*v)**.18
        peaks=sum(a*math.exp(-((v-c)/w)**2) for c,w,a in
                  [(-.83,.15,.55),(-.51,.18,.9),(-.14,.17,.68),(.22,.16,.93),(.55,.20,.61),(.86,.13,.72)])
        height=envelope*(.40+.48*peaks)
        shift=.9*math.sin(x*.22)+.45*math.cos(x*.49)+edge_lag(x)
        for y,z in profile:
            verts.append((x,y*4.0+shift,.06+z*4.1*height))
    for i in range(n-1):
        for j in range(m):a=i*m+j;b=i*m+(j+1)%m;faces.append((a,b,b+m,a+m))
    faces.append(tuple(range(m))[::-1]);faces.append(tuple((n-1)*m+j for j in range(m)))
    return verts,faces


def build(R):
    import bpy,random
    from water_surge_v7 import _ellipsoid
    # Reuse the acquired-water material's photographed-style highlights while
    # removing the old highly metallic glitter response on the main roll.
    basin=R.STATE['flow_material'].copy();basin.name='climax_basin_surface_v8'
    bs=basin.node_tree.nodes['Principled BSDF'];bs.inputs['Alpha'].default_value=.82
    bs.inputs['Metallic'].default_value=0;bs.inputs['Roughness'].default_value=.22
    bs.inputs['Transmission Weight'].default_value=.12
    basin.surface_render_method='DITHERED'
    _basin(R,basin)
    sheetma=basin.copy();sheetma.name='climax_broad_sheet_v8'
    sheetma.node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value=.68
    n,m=85,35;v=[];f=[]
    for layer in range(2):
        for j in range(n):
            for i in range(m):v.append((-34+68*i/(m-1),-19-82*j/(n-1),.85 if layer==0 else .08))
    for layer in range(2):
        for j in range(n-1):
            for i in range(m-1):
                a=layer*n*m+j*m+i
                q=(a,a+1,a+m+1,a+m);f.append(q if layer==0 else q[::-1])
    for j in range(n-1):
        for k in (0,m-1):a=j*m+k;f.append((a,a+m,a+m+n*m,a+n*m))
    for j in (0,n-1):
        for i in range(m-1):a=j*m+i;f.append((a,a+n*m,a+n*m+1,a+1))
    sheet=R.mesh('climax_broad_connected_water_v8',v,f,sheetma)
    for p in sheet.data.polygons:p.use_smooth=True
    crest=R.empty('climax_full_width_front_v8')
    rollmat=_material(R,'climax_clear_surge_v8','#91cbd9',.42,.45,.15)
    verts,faces=_wave_geometry();roll=R.mesh('climax_closed_irregular_roll_v8',verts,faces,rollmat,parent=crest)
    for p in roll.data.polygons:p.use_smooth=True
    # White aerated pockets occupy the upper volume, rather than a flat white
    # ribbon. They remain translucent so the burning stage is visible behind.
    foamv=[];foamf=[];rng=random.Random(4347)
    for i,x in enumerate((-30,-24,-17,-10,-3,5,12,19,26,31)):
        y=rng.uniform(2.0,6.5)+edge_lag(x);z=rng.uniform(5.5,8.5)
        _ellipsoid(foamv,foamf,(x,y,z),(rng.uniform(3.0,4.7),rng.uniform(2.1,3.1),rng.uniform(1.5,2.5)),rng.uniform(-.35,.35))
    foammat=_material(R,'climax_translucent_aeration_v8','#e2eef0',.27,.24,.25)
    foam=R.mesh('climax_foam_volume_lobes_v8',foamv,foamf,foammat,parent=crest)
    for p in foam.data.polygons:p.use_smooth=True
    foam.visible_shadow=False
    # Retained CC0 white-puff bitmaps give small spray pockets at the wave foot.
    sprays=[]
    for i,x in enumerate((-30,-23,-15,-7,1,9,17,25,31)):
        ob=R.particle('steam',(x,-20,2.8+(i%3)*.8),(3.7,2.5,1))
        sprays.append((ob,x,i))
    jets=[]
    from climax_fidelity_v8 import OUTLETS
    for i,x in enumerate(OUTLETS):
        verts=[];faces=[];rows=15;cols=7
        for layer in range(2):
            for j in range(rows):
                u=j/(rows-1)
                for k in range(cols):
                    q=2*k/(cols-1)-1
                    verts.append((x+q*(1.18+.55*u),-1.1-5*u,.72+.3*math.sin(u*math.pi) if layer==0 else .10))
        for layer in range(2):
            for j in range(rows-1):
                for k in range(cols-1):
                    a=layer*rows*cols+j*cols+k;q=(a,a+1,a+cols+1,a+cols);faces.append(q if layer==0 else q[::-1])
        for j in range(rows-1):
            for k in (0,cols-1):a=j*cols+k;faces.append((a,a+cols,a+cols+rows*cols,a+rows*cols))
        ob=R.mesh('climax_outlet_water_v8',verts,faces,basin);jets.append(ob)
    # A proof-specific copy changes no material in the regular torch shots.
    copies={}
    for ob,loc,sc,i in R.STATE['fires']:
        src=ob.data.materials[0]
        if src.name not in copies:
            ma=src.copy();ma.name=src.name+'_climax_v8'
            for node in ma.node_tree.nodes:
                if node.type=='EMISSION':node.inputs['Strength'].default_value=1.04
            copies[src.name]=ma
        ob.data=ob.data.copy();ob.data.materials.clear();ob.data.materials.append(copies[src.name])
    R.STATE['climax_water_v8']={'sheet':sheet,'grid':(n,m),'crest':crest,'sprays':sprays,
        'jets':jets,'sheet_material':sheetma,'roll':roll,'foam':foam,
        'roll_vertices':tuple(tuple(v.co) for v in roll.data.vertices),
        'foam_vertices':tuple(tuple(v.co) for v in foam.data.vertices)}


def update(R,scene,t):
    import bpy
    info=R.STATE['climax_water_v8'];fy=front_y(t)
    active=t>=3.62;wide=t>=4.98
    reservoir=bpy.data.objects.get('reservoir')
    if reservoir:reservoir.hide_render=wide
    # The legacy water consumer runs first. Hide its surfaces every absolute
    # frame so neither shard order nor a previous frame can reveal them again.
    for key in ('flow_root','flood','stage_wash'):
        if R.STATE.get(key):R.hide_tree(R.STATE[key],True)
    for ob,_,_,_ in R.STATE.get('side_outlet_flow_v7',[]):ob.hide_render=True
    for ob in R.STATE.get('side_outlet_inlets_v7',[]):ob.hide_render=True
    for ob in info['jets']:ob.hide_render=not active
    sheet=info['sheet'];sheet.hide_render=not wide
    n,m=info['grid'];reach=min(-19.,fy+1.5);wet=clamp((t-5.3)/1.0)
    for layer in range(2):
        for j in range(n):
            u=j/(n-1)
            for k in range(m):
                v=2*k/(m-1)-1;half=27+7*smooth((u-.15)/.45)
                end=min(-19.001,reach+edge_lag(v*half))
                y=-19+(end+19)*u
                # The source late wide submerges the lower legs and the deck
                # fascia. The original ankle-deep sheet left everyone dry.
                depth=1.32*smooth((t-5.7)/.6)*smooth((-y-19.)/9.)
                z=.68+depth+.10*math.sin(y*.9+v*8+t*6)+.055*math.sin(y*2.1-v*14-t*4)
                sheet.data.vertices[layer*n*m+j*m+k].co=(v*half,y,z if layer==0 else .07)
    sheet.data.update()
    crest=info['crest'];crest.location=(0,fy+6.4,.36)
    crest.scale=(.60+.40*smooth((t-4.98)/.55),1,1-.55*smooth((t-6.0)/.38))
    # Aeration grows downstream; the rear of the surge cannot rise through
    # the masonry wall. Re-evaluate original vertices at every absolute time.
    for key in ('roll','foam'):
        ob=info[key]
        for vertex,p in zip(ob.data.vertices,info[key+'_vertices']):
            world_y=crest.location.y+p[1]
            grow=max(.10,min(1.,(-world_y-5.)/12.))
            vertex.co=(p[0],p[1],p[2]*grow)
        ob.data.update()
    R.hide_tree(crest,not wide or t>6.47)
    for ob,x,i in info['sprays']:
        ob.hide_render=not wide or t>6.47
        ob.location=(x+.6*math.sin(t*2+i),fy+edge_lag(x)-.8,2.2+(i%3)*.8)
        ob.rotation_euler=(scene.camera.location-ob.location).to_track_quat('Z','Y').to_euler()
    # Extinguish by the physical passing front, not one simultaneous global
    # fade. Keep only the source-observed small curtain embers in its insert.
    stage_ids=R.STATE.get('climax_stage_fire_ids_v8',set())
    for ob,loc,sc,i in R.STATE.get('fires',[]):
        extinction=smooth((loc[1]-fy-edge_lag(loc[0])+1.5)/6.) if wide else 0.
        k=1-extinction
        if i in (18,20,22) and 6.4<=t<7.9:k=max(k,.14*(1-smooth((t-6.4)/1.5)))
        ob.hide_render=k<.018
        base=loc[2]-sc[1]*.88
        ob.location=(loc[0],loc[1],base+sc[1]*k*.88)
        ob.scale=(sc[0]*(.92+.08*math.sin(t*13+i))*k,sc[1]*(.94+.10*math.sin(t*16+i*.7))*k,1)
        ob.rotation_euler=(scene.camera.location-ob.location).to_track_quat('Z','Y').to_euler()
    for ob,loc,sc,i in R.STATE.get('smokes',[]):
        extinction=smooth((loc[1]-fy-edge_lag(loc[0])-1.0)/8.) if wide else 0.
        k=1-extinction
        ob.hide_render=k<.02 or (i<70 and i%3!=0)
        ob.location=(loc[0]+.4*math.sin(t+i),loc[1],loc[2]+(t*.45+i*.13)%1.7)
        ob.scale=(sc[0]*1.35*k,sc[1]*.78*k,1)
        ob.rotation_euler=(scene.camera.location-ob.location).to_track_quat('Z','Y').to_euler()
    for ob,loc,i in R.STATE.get('steam',[]):
        # Local white steam follows the water; none before it reaches the fuel.
        passage=smooth((loc[1]-fy+1.0)/5.) if wide else 0.
        k=passage*(1-smooth((t-6.55)/1.8))
        ob.hide_render=k<.025
        ob.location=(loc[0],loc[1],loc[2]+k*.9)
        ob.scale=(2.1*k,1.65*k,1)
        ob.rotation_euler=(scene.camera.location-ob.location).to_track_quat('Z','Y').to_euler()
    # Wet material state follows the observed arrival over the plaza.
    for mix,bs,rough in R.STATE.get('wet_stage_controls',[]):
        amount=smooth((STAGE_FRONT-fy)/6.) if wide else 0.
        mix.inputs[0].default_value=amount;bs.inputs['Roughness'].default_value=rough*(1-amount)+.32*amount


STAGE_FRONT=-31.8
