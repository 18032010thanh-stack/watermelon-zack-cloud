"""Original costume meshes on the existing R6 rig, not a replacement rig."""
import math
import bpy
import sets as S
from proplib import Kit

def customize(name,rig):
    if name not in ('grandpa','reaper'): return
    parts=rig['parts'];col=rig['collection']
    for ob in list(col.objects):
        if ob.type=='MESH' and ob not in parts.values(): bpy.data.objects.remove(ob,do_unlink=True)
    def attach(kit,parent):
        kit.root.parent=parent
        for ob in [kit.root,*kit.root.children]:
            if col not in ob.users_collection: col.objects.link(ob)
            for old in list(ob.users_collection):
                if old!=col: old.objects.unlink(ob)
    head=rig['joints']['Head']
    if name=='grandpa':
        k=Kit('silver hair')
        k.sphere(.64,(0,-.13,.93),'#d3d0c9',scale=(1.01,.87,.34),rough=.85)
        for side in (-1,1): k.sphere(.38,(side*.50,-.06,.56),'#e1ded6',scale=(.55,1.18,1.08),rough=.84)
        k.box((.72,.20,.18),(0,.56,.32),'#d7d4cd',bevel=.05)
        attach(k,head)
        # Classic, simple brown/blue cardigan. No source texture copying.
        shirt=S.mat('grandpa cardigan','#526876',.85)
        for pname in ('Torso','Left Arm','Right Arm'):
            parts[pname].data.materials.clear();parts[pname].data.materials.append(shirt)
        return
    cloth=S.mat('reaper charcoal','#252636',.88)
    skull=S.mat('reaper skull','#e0dac7',.84)
    for pname,ob in parts.items():
        ob.data.materials.clear();ob.data.materials.append(skull if pname=='Head' else cloth)
    k=Kit('reaper hood')
    hood='#482c3e'
    k.box((1.75,1.55,.52),(0,-.05,1.14),hood,bevel=.2)
    k.box((1.75,.55,1.5),(0,-.72,.54),hood,bevel=.19)
    for side in (-1,1):
        k.box((.42,1.48,1.38),(side*.73,-.02,.54),hood,rot=(0,side*-7,0),bevel=.18)
        k.box((.31,.10,.25),(side*.25,.60,.65),'#11121b',bevel=.07)
    k.box((.18,.09,.20),(0,.62,.44),'#252530',bevel=.04)
    k.box((.72,.11,.24),(0,.6,.20),'#15141b',bevel=.04)
    for x in (-.26,-.09,.09,.26): k.box((.13,.08,.15),(x,.67,.24),'#e9e4d3',bevel=.025)
    attach(k,head)
    # Robe hem adds a clear silhouette while the authored legs retain their movement.
    torso=Kit('reaper robe collar')
    torso.box((2.35,1.22,.45),(0,0,.68),hood,bevel=.13)
    attach(torso,rig['joints']['Torso'])
    # Stylized fantasy prop follows the native right hand; no impact animation.
    hand=rig['joints']['Right Arm'];staff=Kit('reaper scythe')
    staff.cyl(.075,4.1,(.12,.12,-.8),'#60424c',rot=(90,0,0),sides=12)
    # Staff oriented along local Y so it becomes upright in the forward-raised hand pose.
    staff.box((1.72,.18,.24),(-.75,2.05,-.8),'#a7b8c4',rot=(0,18,0),bevel=.06)
    staff.box((.75,.16,.23),(-1.67,1.82,-.8),'#c0cbd1',rot=(0,0,28),bevel=.045)
    staff.box((.48,.15,.18),(-2.07,1.59,-.8),'#c0cbd1',rot=(0,0,45),bevel=.035)
    attach(staff,hand)
