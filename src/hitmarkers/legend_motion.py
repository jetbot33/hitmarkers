"""Pure timeline for Worldbreaker. Milliseconds; no Qt dependency."""
from math import sin, pi, cos

def clamp(v): return max(0., min(1., v))
def smooth(v):
    v=clamp(v);return v*v*(3-2*v)
def part_pose(part,t):
    q=clamp((t-part['start'])/(part['end']-part['start']))
    # C2-continuous arrival, with a small controlled overshoot and zero terminal velocity.
    z=q*q*q*(10+q*(-15+6*q))
    if q>.66: z+=part['overshoot']*sin(pi*(q-.66)/.34)**2
    v=1-z
    return (part['dx']*v,part['dy']*v,part['angle']*v,1+(part['scale']-1)*v,smooth(q/.18))
def impact(t):
    q=clamp((t-1020)/240)
    return 1+.055*sin(pi*q)**2-.009*sin(2*pi*q)**2*q

def alpha(t):return 1-smooth((t-3500)/500)
def sheen(t):
    q=clamp((t-1120)/540)
    return (-160+755*q,.56*sin(pi*q)**2)

def next_boundary(t):
    """During static hold the owner can schedule one wakeup instead of repainting."""
    return 3500 if 1700<=t<3500 else None

# deterministic, limited particles. angle, distance, lifetime, size
SPARKS=tuple((a*pi/180,d,l,s) for a,d,l,s in [(-145,83,220,2.1),(-118,68,185,1.7),(-63,94,240,2.3),(-29,76,190,1.6),(22,62,210,1.8),(143,66,215,1.7)])
def particles(t):
    for a,d,l,s in SPARKS:
        q=(t-1020)/l
        if 0<=q<1:
            u=1-(1-q)**2
            yield (219+cos(a)*d*u,178+sin(a)*d*u+14*q*q,s*(1-.6*q),smooth(q/.10)*(1-q)**2)
