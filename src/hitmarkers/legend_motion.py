"""Worldbreaker V11: preserve initial sword velocity, increase acceleration, circular pressure fronts."""
from math import sin, pi

LOCK = 960
RECOIL = 295
SHINE_START = 1340
SHINE_END = 1850
HOLD_START = SHINE_END
FADE_START = 3500
DURATION = 4000
APPROACH_RATIO = 1160 / 1200  # V9 outer-frame and sword launch timing
# Original V8 sword transforms. Guard and ruby deliberately share origin and motion.
METAL = {
    'part-A-4': (536,0,166,0,1,220.81,311.98),
    'part-A-2': (618,0,-160,0,1,218.81,66.68),
    'part-A-3': (745,0,-88,0,1,218.87,188.81),
    'part-A-1': (745,0,-88,0,1,218.87,188.81),
    'part-A-0': (691,0,153,0,1,222,401.11),
}
FRAME = {
    'part-A-8': (0,340,132,14,24,.98),
    'part-A-7': (14,340,-132,14,-24,.98),
    'part-A-6': (115,475,86,54,16,.98),
    'part-A-5': (138,490,-86,54,-16,.98),
}

def clamp(v): return max(0., min(1., v))
def smooth(v):
    v=clamp(v); return v*v*(3-2*v)
def envelope(d,attack,decay):
    if d<0 or d>=attack+decay:return 0.
    return smooth(d/attack) if d<attack else (1-(d-attack)/decay)**2

def approach(t,start):
    q=clamp((t-start)/(LOCK-start))
    linear=.42*(LOCK-start)/(1000-start)
    return 1-(linear*q+(1-linear)*q*q)

def part_pose(part,t):
    """Return None before arrival, otherwise dx,dy,angle,scale,opacity,cx,cy."""
    key=part['id']
    if key in METAL:
        start,dx,dy,angle,scale,cx,cy=METAL[key]
        start*=APPROACH_RATIO
        if t<start:return None
        v=approach(t,start)
        return dx*v,dy*v,angle*v,1+(scale-1)*v,smooth((t-start)/48),cx,cy
    start,contact,dx,dy,angle,scale=FRAME[key]
    tv=t/(APPROACH_RATIO*1.18*1200/1320)
    if tv<start:return None
    fabric=key in ('part-A-6','part-A-5')
    q=clamp((tv-start)/(contact-start))
    if tv<contact:v=1-(smooth(q) if fabric else q*q*(.52+.48*q))
    else:
        u=clamp((tv-contact)/(122 if fabric else 120))
        v=-(.035 if fabric else .065)*sin(3*pi*u)*(1-u)**2
    return dx*v,dy*v,angle*v,1+(scale-1)*v,smooth(q/.13),part['cx'],part['cy']

def interpolate(t,frames):
    if t<=frames[0][0]:return frames[0][1]
    for (a,x),(b,y) in zip(frames,frames[1:]):
        if t<=b:return x+(y-x)*smooth((t-a)/(b-a))
    return frames[-1][1]

_X=((0,1),(17,1.055),(55,1.205),(105,1.135),(165,.966),(228,1.025),(310,1))
_Y=((0,1),(17,.955),(55,1.18),(105,1.12),(165,.97),(228,1.018),(310,1))
_OFFSET=((0,0),(17,12),(55,-8),(105,-3),(165,4),(228,-1),(310,0))

def impact(t):
    d=(t-LOCK)*310/RECOIL
    laurel=.036*envelope(t/APPROACH_RATIO-401.2*1200/1320,20,115)
    return interpolate(d,_X)+laurel,interpolate(d,_Y)+laurel,interpolate(d,_OFFSET)

def alpha(t):return 1-smooth((t-FADE_START)/(DURATION-FADE_START))
def sheen(t):
    q=clamp((t-SHINE_START)/(SHINE_END-SHINE_START))
    return -160+755*q,.88*sin(pi*q)**2

def ribbon(t):
    q=clamp((t-LOCK)/245)
    return smooth(q/.20),.76+.24*(1-(1-q)**3)+.13*envelope(t-LOCK-28,26,132),9*(1-q)

def ring_pose(d):
    """Two independently expanding pressure fronts, in master-art coordinates."""
    q=clamp(d/400); u=clamp((d-26)/360)
    v=1-(1-q)**2.6; w=1-(1-u)**2.3
    return ((16+270*v,16+270*v,.86*smooth(d/10)*(1-q)**1.5,5*(1-.65*q)),
            (23+285*w,23+285*w,.37*smooth((d-26)/14)*(1-u)**1.5,1.7))

def next_boundary(t):return FADE_START if HOLD_START<=t<FADE_START else None
