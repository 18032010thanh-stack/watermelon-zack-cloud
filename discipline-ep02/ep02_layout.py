"""EP02-only contact registration. V1 gait, rig, root progression and event frames are unchanged."""
# Positions are local to the legacy prop's world step. Each contact is in the
# same coordinate system as the drawn surface, with no independent rescaling.
LAYOUT = {
    'door': ((-12,-5), {85:(-77,-238)}),
    'tv': ((-34,8), {149:(-101,-194)}),
    'phone': ((30,-32), {396:(-54,-153),408:(-54,-153),420:(-54,-78)}),
    'burger': ((41,-12), {480:(-74,-96),492:(-74,0)}),
    'slot': ((51,-20), {736:(-71,-99),750:(-38,-125),762:(-71,-50)}),
    'drinks': ((8,-8), {822:(-84,-145),834:(-84,-220)}),
    'bed': ((12,-30), {888:(-142,-126),906:(-142,7)}),
}

def offset(name, frame):
    return LAYOUT[name][0]

def contact(name,stage,kind='hand',secondary=False,frame=None):
    from motion import prop_world_step
    f=stage.frame if frame is None else frame
    off,pts=LAYOUT[name]
    key=min(pts,key=lambda t:abs(t-f))
    p=pts[key]
    x,y=stage.foot(prop_world_step(name),lane=.5)
    return (x+off[0]+p[0],y+off[1]+p[1])

def origin(stage,name):
    from motion import prop_world_step
    x,y=stage.foot(prop_world_step(name),lane=.5)
    dx,dy=offset(name,stage.frame)
    return x+dx,y+dy
