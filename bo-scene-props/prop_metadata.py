"""Shared planner and renderer metadata. Candidate sizes and grips only."""
SMALL={
    "bo_flashlight":dict(size=(.58,1.43,.58),hand=True,grip=(0,0,-1.38),hold_rot=(-90,0,0)),
    "bo_headlamp":dict(size=(1.67,1.93,.51)),
    "bo_four_lamp_hat":dict(size=(2.33,2.71,.78)),
    "bo_bread_basket":dict(size=(1.844,1.26,1.18),hand=True,grip=(0,0,-1.45),hold_rot=(-90,0,0)),
}
LARGE={
    "bo_ice_van":dict(size=(10.94,20.44,12.463)),
    "bo_rescue_truck":dict(size=(10.88,20.44,9.5)),
    "bo_cargo_truck":dict(size=(10.88,20.44,8.7)),
    "bo_open_bin":dict(size=(6.1,6.1,5.55)),
    "bo_bin_lid":dict(size=(5.98,5.98,.81)),
}
def register(entries=None):
    import propinfo
    entries={**SMALL,**LARGE} if entries is None else entries
    for k,v in entries.items():
        if k in propinfo.PROPS and propinfo.PROPS[k]!=v:
            raise ValueError("metadata collision: "+k)
        propinfo.PROPS[k]=dict(v)
        if v.get("hand"):propinfo.HAND.add(k)
