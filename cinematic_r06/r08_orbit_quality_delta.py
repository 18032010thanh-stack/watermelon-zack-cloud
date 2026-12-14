"""R08 orbit-art correction candidate, staged independently.
Actual F1155/F1430 had flat land shapes and a stepped blue limb.
Native planar painted color interpolation; no image, sphere or external map.
The planet is stylized, not a geographically exact Earth observation.
"""
from planar import *
from functools import lru_cache
CX,CY,R=360.,1965.,1120.
def limb(x):
    return CY-sqrt(max(0.,R*R-(x-CX)**2))
def fbm(x,y):
    return (.50*sin(x*.012+1.7*sin(y*.013))+.28*sin(y*.027+x*.009)
            +.14*cos(x*.054-y*.035)+.08*sin(x*.11+y*.08))
def surface_color(x,y):
    # Continuous painted ocean/land color, lighting and depth; smooth
    # coastline transitions rather than a few identical circular land blobs.
    h=max(0.,y-limb(x))
    p=fbm(x+88,y-47)+.22*sin(y*.016-x*.004)
    n=.5+.5*fbm(x*1.63+62,y*1.49)
    ocean=mix((12,32,64),(32,69,112),n*.72)
    land=mix((30,55,66),(76,95,80),n*.78)
    c=mix(ocean,land,smooth((p-.12)/.22))
    light=clamp(.93+(CX-x)*.00024-h*.00042,.58,1.08)
    atm=.72*math.exp(-h/49.)
    c=mix(tuple(k*light for k in c),(87,153,207),atm)
    # Broad irregular thin cloud bands. Only color, no texture image.
    cloud=fbm(x*1.4-110,y*2.1+190)+.22*sin(x*.025+y*.054)
    opacity=smooth((cloud-.24)/.40)*.54*(1-.66*math.exp(-h/35))
    return mix(c,(181,203,218),opacity)
@lru_cache(maxsize=24)
def painted_surface(left,right,depth):
    # Cache geometry in world-space tiles so separate render shards use
    # identical colors; use consistent grid coordinates for each tile.
    n=max(1,math.ceil((right-left)/12));m=max(1,math.ceil(depth/12))
    xs=[lerp(left,right,i/n) for i in range(n+1)]
    ds=[lerp(0,depth,i/m) for i in range(m+1)]
    p=[[(x,limb(x)+d) for d in ds] for x in xs]
    col=[[rgba(surface_color(x,y)) for x,y in row] for row in p]
    return tuple((tuple([p[i][j],p[i+1][j],p[i+1][j+1],p[i][j+1]]),
                  tuple([col[i][j],col[i+1][j],col[i+1][j+1],col[i][j+1]]))
                 for i in range(n) for j in range(m))
def paint_orbit_earth(pic):
    left,top,right,bottom=pic.view.bounds
    left=max(CX-R+1,48*math.floor((left-24)/48))
    right=min(CX+R-1,48*math.ceil((right+24)/48))
    if left>=right:return
    depth=min(2*R,48*math.ceil(max(48.,bottom-min(limb(left),limb(right),limb(clamp(CX,left,right)))+48)/48))
    surface=pic.batch("Earth / R08 continuous planar painted surface",12)
    for points,colors in painted_surface(int(left),int(right),int(depth)):
        surface.poly(points,colors)
    # One smooth 2D atmospheric band outside the limb with continuous
    # per-vertex alpha, instead of ten disconnected blue arcs.
    rim=pic.batch("Earth / R08 single soft atmospheric edge",13)
    xs=[lerp(left,right,i/128) for i in range(129)]
    bands=[(0,.88),(3,.65),(10,.33),(22,.10),(39,0)]
    for a,z in zip(xs,xs[1:]):
        ya,yz=limb(a),limb(z)
        for (h,c),(hh,cc) in zip(bands,bands[1:]):
            rim.poly([(a,ya-h),(z,yz-h),(z,yz-hh),(a,ya-hh)],
                [rgba((124,186,230),c),rgba((124,186,230),c),
                 rgba((65,132,205),cc),rgba((65,132,205),cc)])
