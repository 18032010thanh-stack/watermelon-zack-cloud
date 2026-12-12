"""Shared visual grammar: material, shape, narrative function and state timing.
No image-generation assets. Palette deliberately separates physical materials."""
from .geometry import clamp,smooth
ZONES=(
    dict(id='LOADING',end=1590,wall='#20252D',beam='#12171E',accent='#BA8748',metal='#717E8C',meaning='exposed saw and breaking loading deck'),
    dict(id='SERVICE',end=4120,wall='#182A30',beam='#0E1C23',accent='#B88851',metal='#70858C',meaning='rope, telescoping platform, lower maintenance route'),
    dict(id='FREIGHT',end=6660,wall='#202936',beam='#101B29',accent='#527F9D',metal='#8795A3',meaning='fallen motor, suspended cargo transfer'),
    dict(id='FAILSAFE',end=12000,wall='#24232A',beam='#17161E',accent='#BE663D',metal='#939AA4',meaning='jammed bridge, rope, pressure gate, illuminated exit'),
)
MATERIALS={
 'rope':{'base':'#9E6A40','edge':'#332218','highlight':'#D0A06A','form':'braided round profile; same anchor and moving grip'},
 'saw':{'base':'#77838E','edge':'#202A35','highlight':'#C7CDD0','form':'cold steel toothed disc and bearing'},
 'wood':{'base':'#A27848','edge':'#493423','highlight':'#C5A06B','form':'slatted pallet, grain, nails'},
 'motor':{'base':'#47768F','edge':'#182D3B','highlight':'#8EA9B8','form':'painted finned body with silver shaft'},
 'cargo':{'base':'#356D91','edge':'#162E42','highlight':'#77A2BA','form':'enamel ribbed container on suspended tray'},
 'pry_bar':{'base':'#AEB7BF','edge':'#353D47','highlight':'#E1E5E8','form':'rigid steel; contact end and moving hand'},
 'warning':{'base':'#C78B3F','edge':'#17191C','highlight':'#F4BE68','form':'amber stripe and mechanical warning'},
 'exit':{'base':'#D9D8BD','edge':'#5F686B','highlight':'#F5F1D7','form':'warm illuminated opening'},
}
def zone_at(x):
    return next((z for z in ZONES if x<z['end']),ZONES[-1])
# New grounded hurdles; bounds are also used in swept-contact QA.
HURDLES=((2530,2850,2644,2724,28,'wood'),(5080,5450,5236,5330,53,'motor'))
SAW=(1470,-32,76)
STABLE_INSANITY=29.72
def madness_fx(t):
    focus=smooth((t-25.05)/.70)*(1-smooth((t-26.72)/.62))
    black=smooth((t-29.74)/.20)*(1-smooth((t-30.43)/.24))
    # Local outline pulses, not repeated full-screen flashes.
    outline=(28.78<=t<29.01) or (29.24<=t<29.48) or t>=29.61
    return {'focus':focus,'black':black,'outline':outline,'stable':t>=STABLE_INSANITY,
            'tremor':smooth((t-28.65)/.30)*(1-smooth((t-30.65)/.30))}
