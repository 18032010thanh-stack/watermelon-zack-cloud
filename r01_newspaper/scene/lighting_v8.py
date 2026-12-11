"""Reference-directed R01 lighting shared by story and proof adapters.

No author source mutation.  Values are reconstruction choices to be checked
against the actual native renders, not measurements of the source scene.
"""
from copy import deepcopy

PROFILES = {
    'day': {
        'ambient': {'color': '#b8c6f2', 'strength': .43},
        'sun': (2.65, 52, -35, '#fff7eb', 2.0),
        'exposure': .04, 'sat': 1.10, 'contrast': .065, 'bloom': .045,
        'fill_scale': .62, 'fill_color': (0.93, .96, 1.0),
    },
    'rain': {
        'ambient': {'color': '#aab8ce', 'strength': .53},
        'sun': (.55, 52, -35, '#d8e2f1', 14),
        'exposure': .03, 'sat': 1.04, 'contrast': .045, 'bloom': .025,
        'fill_scale': .75, 'fill_color': (.91, .95, 1.0),
        'sky': [(0, '#b0b5bf'), (.12, '#8b939f'), (.6, '#6e7886')],
        'clouds': [(.5, '#8992a0'), (.75, '#bac1cb')],
    },
    'interior': {
        'ambient': {'color': '#e9dfd2', 'strength': .35},
        'sun': None, 'exposure': .10, 'sat': 1.055, 'contrast': .055,
        'bloom': .035, 'fill_scale': 1.0, 'fill_color': (1.0, .955, .89),
    },
    'newsroom': {
        'ambient': {'color': '#d6c2b1', 'strength': .26},
        'sun': None, 'exposure': .12, 'sat': 1.035, 'contrast': .075,
        'bloom': .05, 'fill_scale': .90, 'fill_color': (1.0, .94, .84),
    },
    'festival': {
        'ambient': {'color': '#c6d0e4', 'strength': .52},
        # Festival cameras face +Y; their key therefore comes from -Y.
        # The first native gate exposed the old street-oriented backlight.
        'sun': (2.7, 52, 145, '#fff5e7', 2.5),
        'exposure': .04, 'sat': 1.055, 'contrast': .055, 'bloom': .035,
        'fill_scale': .80, 'fill_color': (.97, .975, 1.0),
    },
}

PROFILES['pool'] = deepcopy(PROFILES['day'])
PROFILES['pool'].update(
    sat=1.025, contrast=.05,
    ambient={'color':'#c8d9ed','strength':.62},
    sun=(3.25,42,-15,'#fff8e9',2.5),
    sky=[(0,'#9dcddb'),(.18,'#3cafd4'),(.8,'#0988c5')],
)


def profile_for(variant, rainy=False):
    if rainy:
        return 'rain'
    if variant == 'newsroom_interior':
        return 'newsroom'
    if variant in ('home_room', 'classroom', 'corridor', 'grocery'):
        return 'interior'
    if variant in ('festival_dam', 'climax'):
        return 'festival'
    if variant == 'pool':
        return 'pool'
    return 'day'


def apply(scene, look, variant, rainy=False):
    import sets as S
    key = profile_for(variant, rainy)
    p = deepcopy(PROFILES[key])
    look.update({k: p[k] for k in ('ambient', 'exposure', 'sat', 'contrast', 'bloom')})
    look.update(haze=None, dof=None, lift=(0, 0, 0), bloom_threshold=.95, bloom_size=.32)
    for k in ('sky', 'clouds'):
        if k in p:
            look[k] = p[k]
    S.sky(scene, 'day', look)
    if p['sun']:
        S.sun(*p['sun'])
    scene['r01_v8_light_profile'] = key
    return p


def balance_fills(scene, profile):
    # Scope to the adapter's named soft fills; preserve imported practical lights
    # and animated fire lights, whose role is visible in the reference.
    for ob in scene.objects:
        if ob.type == 'LIGHT' and ob.data.type == 'AREA' and ob.name.startswith('r01_soft_fill'):
            ob.data.energy *= profile['fill_scale']
            ob.data.color = profile['fill_color']
