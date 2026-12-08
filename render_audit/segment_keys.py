"""Content-addressed keys for production segments; no AI, no third-party dependencies."""
from pipeline import key

def render_key(*,engine,asset_dependencies,bake,camera,lighting,profile,runtime,temporal_context):
    # Each value must be a verified digest or canonical serializable settings object.
    return key(dict(engine=engine,assets=asset_dependencies,bake=bake,camera=camera,lighting=lighting,profile=profile,runtime=runtime,temporal_context=temporal_context))

def post_key(render_keys,voice,timings,captions,music,grade,encoder):
    return key(dict(render_keys=render_keys,voice=voice,timings=timings,captions=captions,music=music,grade=grade,encoder=encoder))

def dirty(old,new):
    # segment IDs must not be ordinal position alone; global temporal dependencies included in render key
    return sorted(s for s,k in new.items() if old.get(s)!=k)
