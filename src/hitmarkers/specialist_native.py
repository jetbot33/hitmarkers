"""Native QPainter port of approved SPECIALIST V13 (solid vertical hinge).
Rank III keeps its legacy event key 'master'; no scheduling or audio changes.
Lossless, independently decoded texture groups preserve the approved V13 pixels.
"""
from contextlib import contextmanager
from pathlib import Path
from hashlib import sha256
from math import sin, cos, pi, exp, hypot
import json
from aqt.qt import (QImage, QPainter, QPainterPath, QTransform, QColor, QPen,
                    QBrush, QLinearGradient, QRadialGradient, QPointF, QRectF,
                    QFont, QFontMetricsF, Qt)

DURATION=4800
CONTACT=790
UPPER=(1080,1210)
LOWER=(1140,1270)
S=96/645
MANIFEST_SHA='e3a4111b90820647211fa07f67ba201061617ce1fbd46f0580ccb2ee71dbc3eb'
MOTION={
    'shield_core':(0,280,0,35,.34,0),
    'shield_rim_left':(0,280,-35,-9,.220606,0),
    'shield_rim_right':(0,280,35,-9,.220606,0),
    'sword_rear':(330,790,-90,-122,.25875,-9),
    'sword_front':(395,790,90,-122,.2379518072,9),
}
FIN=('armor_left_upper','armor_right_upper','armor_left_lower','armor_right_lower')
CONTOURS={
 'armor_left_upper':[(81,150),(88,162),(87,174),(105,236),(124,261),(174,302),(173,192),(170,192),(166,188),(137,174),(127,174)],
 'armor_right_upper':[(670,150),(623,175),(611,176),(578,193),(577,302),(627,262),(646,236),(668,158),(666,156)],
 'armor_left_lower':[(91,259),(96,267),(96,280),(125,372),(150,402),(174,436),(174,312),(170,309),(162,309)],
 'armor_right_lower':[(660,259),(638,273),(587,311),(578,310),(577,437),(601,402),(626,372),(657,273),(656,267)],
}
REQUIRED=set(MOTION)|set(FIN)|{'master','metal_mask','shield_clean','contact_rear','contact_front','central_locked','sword_cover'}
PANEL=((20,0),(304,0),(318,14),(318,86),(304,100),(0,100),(0,20))
TRIM=((0,50),(0,20),(20,0),(304,0),(318,14),(318,86),(304,100),(0,100),(0,50))
LENGTHS=tuple(hypot(b[0]-a[0],b[1]-a[1]) for a,b in zip(TRIM,TRIM[1:]))
RECOIL_X=((0,1),(16,.961),(46,1.17),(93,1.047),(145,.983),(198,1.011),(250,1))
RECOIL_Y=((0,1),(16,.922),(46,1.15),(93,1.029),(145,.975),(198,1.008),(250,1))
RECOIL_OFFSET=((0,0),(16,2),(46,-2.3),(93,-.5),(145,.65),(250,0))

def unit(x): return max(0.,min(1.,x))
def smooth(x):
    x=unit(x);return x*x*(3-2*x)
def ease(x): return 1-(1-unit(x))**3
def curve(t,points):
    if t<=points[0][0]:return points[0][1]
    for (a,x),(b,y) in zip(points,points[1:]):
        if t<=b:return x+(y-x)*smooth((t-a)/(b-a))
    return points[-1][1]
def approach(t,start,end,a):
    q=unit((t-start)/(end-start));return a*q+(1-a)*q*q
def pose(t,n):
    st,en,x,y,a,rot=MOTION[n];u=1-approach(t,st,en,a)
    return x*u,y*u,rot*u
def hinge_pose(t,n):
    side=-1 if 'left' in n else 1
    upper='upper' in n;start,end=UPPER if upper else LOWER
    r=1-approach(t,start,end,.32)
    dx,dy,_=pose(t,'shield_rim_left' if side<0 else 'shield_rim_right')
    return side,side*201*S,(-128 if upper else -18)*S,150*pi/180*r,dx,dy,start,end
def kick(t,at,amp):
    d=t-at
    return amp*curve(d,((0,0),(10,1),(29,-.30),(48,.12),(76,0))) if 0<=d<76 else 0.

@contextmanager
def saved(p):
    p.save()
    try:yield
    finally:p.restore()

def rgba(r,g,b,a=1):
    c=QColor(r,g,b);c.setAlphaF(unit(a));return c

def path(points):
    q=QPainterPath();q.moveTo(*points[0])
    for point in points[1:]:q.lineTo(*point)
    q.closeSubpath();return q

def line(p,x1,y1,x2,y2,c,w):
    pen=QPen(c);pen.setWidthF(w);pen.setCapStyle(Qt.PenCapStyle.FlatCap)
    p.setPen(pen);p.drawLine(QPointF(x1,y1),QPointF(x2,y2))

def grad(g,stops):
    for at,c in stops:g.setColorAt(at,QColor(c) if isinstance(c,str) else c)
    return g

def opacity(p,a):p.setOpacity(p.opacity()*unit(a))

class Art:
    def __init__(self):
        root=Path(__file__).parent/'specialist_runtime'
        raw=(root/'layers.json').read_bytes()
        if sha256(raw).hexdigest()!=MANIFEST_SHA:raise ValueError('SPECIALIST V13 manifest checksum mismatch')
        manifest=json.loads(raw)
        if set(manifest['layers'])!=REQUIRED:raise ValueError('SPECIALIST V13 layer mismatch')
        if set(manifest['assets'])!={'completed','shield_clean','shield_core','shield_detail','hardware'}:raise ValueError('SPECIALIST V13 asset mismatch')
        fmt=QImage.Format.Format_ARGB32_Premultiplied
        self.images={};self.bounds={};self.fin_scratch={};self.folded={}
        for asset,meta in manifest['assets'].items():
            file=root/(asset+'.png');data=file.read_bytes()
            if len(data)!=meta['size'] or sha256(data).hexdigest()!=meta['sha256']:
                raise ValueError('SPECIALIST V13 texture checksum mismatch: '+asset)
            atlas=QImage(str(file))
            if atlas.isNull() or [atlas.width(),atlas.height()]!=meta['dimensions']:
                raise ValueError('SPECIALIST V13 texture dimensions invalid: '+asset)
            for n,v in manifest['layers'].items():
                if v['asset']!=asset:continue
                x,y,w,h=v['rect'];l,t,r,b=v['box']
                if not (x>=0 and y>=0 and x+w<=atlas.width() and y+h<=atlas.height() and w==r-l and h==b-t and w>0 and h>0):
                    raise ValueError('SPECIALIST V13 layer bounds invalid: '+n)
                self.images[n]=atlas.copy(x,y,w,h).convertToFormat(fmt);self.bounds[n]=(l,t)
                if n in FIN:self.fin_scratch[n]=QImage(w,h,fmt)
        if set(self.images)!=REQUIRED:raise ValueError('SPECIALIST V13 layer extraction incomplete')
        self.scratch=QImage(752,752,fmt);self.mask=QImage(752,752,fmt)
        self.mask.fill(Qt.GlobalColor.transparent)
        q=QPainter(self.mask)
        try:self.draw(q,'metal_mask')
        finally:q.end()
        # Precompute the static folded face; reuse small buffers for active hinge motion.
        for n in FIN:self.folded[n]=self.dim_fin(n,.66+.34*abs(cos(150*pi/180))).copy()
        self.panel=path(PANEL)
        self.ruby=path(((377,458),(411,485),(411,550),(377,585),(344,550),(344,485)))
        self.fonts=[]
        for text,size in (('SPECIALIST',23),('KNOWLEDGE HONED',11)):
            f=QFont('Arial');f.setPixelSize(size);f.setBold(True)
            while size>8 and QFontMetricsF(f).horizontalAdvance(text)>175:
                size-=1;f.setPixelSize(size)
            self.fonts.append(f)

    def draw(self,p,n,im=None):
        p.drawImage(QPointF(*self.bounds[n]),self.images[n] if im is None else im)

    def dim_fin(self,n,factor):
        im=self.fin_scratch[n];q=QPainter(im)
        try:
            q.setCompositionMode(QPainter.CompositionMode.CompositionMode_Source)
            q.drawImage(0,0,self.images[n]);q.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceAtop)
            q.fillRect(im.rect(),rgba(0,0,0,1-factor))
        finally:q.end()
        return im

    def piece(self,p,n,x=0,y=0,a=0):
        with saved(p):
            p.translate(x,y);p.rotate(a);p.scale(S,S);p.translate(-376,-376);self.draw(p,n)

    def travel(self,p,t,n):self.piece(p,n,*pose(t,n))

    def sidewall(self,p,n,h,w,depth):
        side,px,py,_,dx,dy,_,_=h
        thickness=1.65*depth*smooth((.46-abs(w))/.46)
        if thickness<.025:return
        offset=side*thickness;ox=dx+px;oy=dy+py
        def project(v):
            u=(v[0]-376)*S-px;z=(v[1]-376)*S-py
            return ox+w*u,oy+z+side*.12*depth*u
        pts=[project(v) for v in CONTOURS[n]];q=QPainterPath();q.setFillRule(Qt.FillRule.WindingFill)
        for a,b in zip(pts,pts[1:]+pts[:1]):
            q.moveTo(*a);q.lineTo(*b);q.lineTo(b[0]+offset,b[1]);q.lineTo(a[0]+offset,a[1]);q.closeSubpath()
        g=grad(QLinearGradient(ox,0,ox+offset,0),((0,'#4c361d'),(.42,'#b99a63'),(.76,'#e0be80'),(1,'#79552c')))
        p.fillPath(q,QBrush(g))

    def fin(self,p,t,n):
        h=hinge_pose(t,n);side,px,py,a,dx,dy,start,end=h;w=cos(a);depth=sin(a)
        if start<=t<end:self.sidewall(p,n,h,w,depth)
        im=self.images[n] if t>=end else self.folded[n] if t<=start else self.dim_fin(n,.66+.34*abs(w))
        with saved(p):
            p.translate(dx+px,dy+py);p.setWorldTransform(QTransform(w,side*.12*depth,0,1,0,0),True)
            p.translate(-px,-py);p.scale(S,S);p.translate(-376,-376);self.draw(p,n,im)

    def glow(self,p,x,y,r,a):
        if a<=0:return
        g=grad(QRadialGradient(QPointF(x,y),r),((0,rgba(255,231,179,a)),(1,rgba(255,231,179,0))))
        p.fillRect(QRectF(x-r,y-r,2*r,2*r),QBrush(g))

    def spark(self,p,t,x,y,at,direction,amount,span=110,reach=19):
        d=t-at
        if not 0<=d<span:return
        q=d/span;dist=1+reach*(1-(1-q)**2.5)
        with saved(p):
            opacity(p,amount*(1-q)**1.8);p.translate(x,y);p.rotate(direction*180/pi)
            line(p,dist,0,dist+4*(1-q),0,QColor('#fff0c7'),.8)

    def weld(self,p,t,at,x,y,side):
        d=t-at
        if not 0<=d<112:return
        a=smooth(d/5)*exp(-d/24);self.glow(p,x,y,10,.25*a)
        with saved(p):
            opacity(p,a*.95);line(p,x,y-5,x,y+5,QColor('#fff1c6'),1.05)
        for off,amp,r in ((-.63,.75,13),(.48,.6,11),(-1.02,.35,9)):
            self.spark(p,t,x,y,at,off if side==1 else pi-off,amp,96,r)

    def trim(self,p,t):
        progress=unit(.25*ease(t/280)+.25*ease((t-280)/130)+.50*ease((t-CONTACT)/105))
        pen=QPen(QColor('#594b34'));pen.setWidthF(.75);p.strokePath(self.panel,pen)
        remaining=progress*sum(LENGTHS);q=QPainterPath();q.moveTo(*TRIM[0])
        for a,b,length in zip(TRIM,TRIM[1:],LENGTHS):
            if remaining<=0:break
            u=min(1.,remaining/length);q.lineTo(a[0]+(b[0]-a[0])*u,a[1]+(b[1]-a[1])*u);remaining-=length
        g=grad(QLinearGradient(0,0,318,100),((0,'#d6b47b'),(.55,'#927341'),(1,'#e9c779')))
        p.strokePath(q,QPen(QBrush(g),1.));e=ease((t-CONTACT)/105)
        p.fillRect(QRectF(313,50-31*e,3,62*e),QColor('#d5ad57'))

    def shimmer(self,p,t):
        if not 1420<=t<1900:return
        u=(t-1420)/480;x=-240+1230*u;self.scratch.fill(Qt.GlobalColor.transparent)
        q=QPainter(self.scratch)
        try:
            g=grad(QLinearGradient(x-45,180,x+45,540),((0,rgba(255,239,200,0)),(.38,rgba(255,234,190,.06)),(.5,rgba(255,251,225,.87*sin(pi*u))),(.62,rgba(255,234,190,.06)),(1,rgba(255,239,200,0))))
            q.fillRect(QRectF(0,0,752,752),QBrush(g));q.setCompositionMode(QPainter.CompositionMode.CompositionMode_DestinationIn);q.drawImage(0,0,self.mask)
        finally:q.end()
        with saved(p):
            p.scale(S,S);p.drawImage(QPointF(-376,-376),self.scratch)

    def emblem(self,p,t):
        d=t-CONTACT
        for delay,amp,span,r0,rmax,sw in ((0,.88,410,19,72,2.),(43,.36,350,25,76,1.1)):
            q=(d-delay)/span
            if 0<=q<1:
                with saved(p):
                    opacity(p,amp*smooth((d-delay)/9)*(1-q)**1.55);r=r0+(rmax-r0)*(1-(1-q)**2.5)
                    pen=QPen(QColor('#ffe4ae'));pen.setWidthF(sw*(1-.55*q));p.setPen(pen);p.setBrush(Qt.BrushStyle.NoBrush);p.drawEllipse(QPointF(0,-5),r,r)
        with saved(p):
            p.translate(0,curve(d,RECOIL_OFFSET));p.scale(curve(d,RECOIL_X),curve(d,RECOIL_Y))
            with saved(p):
                p.translate(0,kick(t,280,1.6)+kick(t,UPPER[1],1.35)+kick(t,LOWER[1],1.45))
                if t>=LOWER[1]:self.piece(p,'master')
                else:
                    for n in FIN:
                        if t>=(UPPER if 'upper' in n else LOWER)[1]:self.fin(p,t,n)
                    if t<280:
                        for n in ('shield_rim_left','shield_rim_right','shield_core'):self.travel(p,t,n)
                    elif t>=CONTACT:self.piece(p,'central_locked')
                    else:
                        self.piece(p,'shield_clean')
                        for n,st in (('contact_rear',735),('contact_front',745)):
                            a=smooth((t-st)/(CONTACT-st))
                            if a>0:
                                with saved(p):opacity(p,a);self.piece(p,n)
                    for n in FIN:
                        if t<(UPPER if 'upper' in n else LOWER)[1]:self.fin(p,t,n)
                    if t>=CONTACT:self.piece(p,'sword_cover')
            if t<CONTACT:
                for n in ('sword_rear','sword_front'):self.travel(p,t,n)
            if 0<=d<110:
                with saved(p):
                    p.scale(S,S);p.translate(-376,-376);p.setClipPath(self.ruby,Qt.ClipOperation.IntersectClip)
                    u=d/110;x=320+115*u;g=grad(QLinearGradient(x-10,0,x+10,0),((0,rgba(255,191,200,0)),(.5,rgba(255,220,222,.61*sin(pi*u))),(1,rgba(255,191,200,0))))
                    p.fillRect(QRectF(0,0,752,752),QBrush(g))
            self.shimmer(p,t)
        q=t-280
        if 0<=q<112:self.glow(p,0,-8,21,.17*smooth(q/6)*exp(-q/34))
        for at,y in ((UPPER[1],-19),(LOWER[1],1)):
            for side in (-1,1):self.weld(p,t,at,side*201*S,y,side)
        if 0<=d<180:self.glow(p,0,-5,48,.34*smooth(d/8)*exp(-d/47))
        for angle,a in ((-.9,.8),(-2.2,.8),(.65,.6),(2.5,.6),(-1.55,.65),(1.5,.45)):
            self.spark(p,t,0,-5,CONTACT,angle,a,135,23)

    def paint(self,p,t):
        t=max(0,min(DURATION,t));alpha=t/70 if t<70 else (DURATION-t)/500 if t>4300 else 1
        if alpha<=0:return
        dx=curve(t,((0,38),(85,-5),(160,0),(4300,0),(4800,12)))
        with saved(p):
            p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform);opacity(p,alpha);p.translate(32+dx,42)
            bg=grad(QLinearGradient(0,0,318,0),((0,rgba(39,36,29,.83)),(.45,rgba(24,26,29,.94)),(1,rgba(15,17,20,.97))))
            p.fillPath(self.panel,QBrush(bg));self.trim(p,t)
            with saved(p):p.translate(63,50);self.emblem(p,t)
            te=ease((t-CONTACT)/95)
            if te>0:
                with saved(p):
                    p.setClipRect(QRectF(122,18,182*te,62),Qt.ClipOperation.IntersectClip);p.translate(7*(1-te),0)
                    for text,font,y,c in (('SPECIALIST',self.fonts[0],44,'#f7d998'),('KNOWLEDGE HONED',self.fonts[1],65,'#d3be96')):
                        p.setFont(font);p.setPen(QColor(c));p.drawText(QPointF(123,y),text)
                    line(p,123,77,123+171*ease((t-CONTACT)/108),77,QColor('#b39355'),.9)

_cached=None
def get_art():
    global _cached
    if _cached is None:_cached=Art()
    return _cached

def paint_hud(p,art,t):art.paint(p,t)
