"""Native cached Worldbreaker V10; existing HUD owns layout, alpha, title and timer."""
from pathlib import Path
import json, logging
from math import sin, cos
from time import perf_counter_ns
from aqt.qt import (QImage,QPainter,QLinearGradient,QRadialGradient,QColor,QBrush,QPen,QRectF,QPointF,Qt)
from .legend_motion import (LOCK,SHINE_START,SHINE_END,DURATION,APPROACH_RATIO,clamp,smooth,part_pose,impact,sheen,envelope,ring_pose)
ASSETS=Path(__file__).with_name('legend_assets')
_cache=None
_failed=False
_preload_ms=None
_log=logging.getLogger(__name__)

def warmup():
    global _cache,_preload_ms
    if _cache is None:
        started=perf_counter_ns();m=json.loads((ASSETS/'motion.json').read_text())
        def load(name):
            i=QImage(str(ASSETS/name)).convertToFormat(QImage.Format.Format_ARGB32_Premultiplied)
            if i.isNull():raise ValueError('Missing Worldbreaker cache: '+name)
            return i
        complete=load('complete.png');mask=load('metal-mask.png')
        layers=[(p,load(p['file']),QRectF(p['box'][0],p['box'][1],p['box'][2]-p['box'][0],p['box'][3]-p['box'][1])) for p in m['parts']]
        reflection=QImage(complete.size(),QImage.Format.Format_ARGB32_Premultiplied)
        _cache=(complete,mask,layers,reflection);_preload_ms=(perf_counter_ns()-started)/1e6
    return _cache

def cache_metrics():
    if _cache is None:return None
    full,mask,layers,reflection=_cache
    return {'cold_prepare_ms':_preload_ms,'image_bytes':sum(i.sizeInBytes() for i in (full,mask,reflection,*[layer[1] for layer in layers]))}

def preload():
    global _failed
    if _failed:return False
    try:warmup();return True
    except Exception:
        _failed=True;_log.exception('Worldbreaker cache preload failed');return False

_SPARKS=tuple((cos(j*2.399963+.62),sin(j*2.399963+.62),109+(j%4)*13,'#fff3ca' if j%3==0 else '#eeb56a') for j in range(12))
def _burst(p,t,alpha):
    d=t-LOCK;q=d/350
    if not 0<=q<1:return
    attack=smooth(d/10);fall=(1-q)**2;travel=1-(1-q)**3
    p.save()
    try:
        p.translate(219,189);p.setBrush(Qt.BrushStyle.NoBrush)
        f=envelope(d,9,85)
        if f>0:
            p.setOpacity(alpha*.90*f);g=QRadialGradient(QPointF(0,0),66)
            g.setColorAt(0,QColor(255,249,219,250));g.setColorAt(.27,QColor(255,197,82,140));g.setColorAt(1,QColor(255,163,52,0))
            p.fillRect(QRectF(-66,-66,132,132),QBrush(g));p.setPen(QPen(QColor('#fff0bb'),3.5))
            ll=82+30*travel;p.drawLine(QPointF(-ll,0),QPointF(ll,0));p.drawLine(QPointF(0,-26),QPointF(0,26))
        p.setOpacity(alpha*attack*fall)
        for x,y,dist,color in _SPARKS:
            rad=dist*travel;tail=max(0,rad-(18+25*(1-q)));dy=18*q*q
            pen=QPen(QColor(color),3.2*(1-.6*q));pen.setCapStyle(Qt.PenCapStyle.RoundCap);p.setPen(pen)
            p.drawLine(QPointF(x*tail,y*tail+dy),QPointF(x*rad,y*rad+dy))
    finally:p.restore()

def _rings(p,t,alpha):
    d=t-LOCK
    if not 0<=d<400:return
    p.save()
    try:
        p.translate(219,189);p.setBrush(Qt.BrushStyle.NoBrush)
        for rx,ry,opacity,width in ring_pose(d):
            if opacity<=0:continue
            p.setOpacity(alpha*opacity);p.setPen(QPen(QColor('#ffe1a0'),width))
            p.drawEllipse(QPointF(0,0),rx,ry)
    finally:p.restore()

def paint_legend(p,t):
    if not 0<=t<DURATION or not preload():return
    full,mask,layers,reflection=_cache
    p.save()
    try:
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform,True)
        p.scale(84/455,84/455)
        base_alpha=p.opacity();kx,ky,y=impact(t);p.translate(0,y);p.scale(kx,ky);p.translate(-217.5,-227.5)
        if t<LOCK:
            p.setOpacity(base_alpha*.9*smooth((t/APPROACH_RATIO-75*1200/1320)/(219*1200/1320)))
            p.setPen(Qt.PenStyle.NoPen);p.setBrush(QColor('#121112'));p.drawEllipse(QPointF(217.5,250.25),152.25,145.6)
            for part,img,rect in layers:
                pose=part_pose(part,t)
                if pose is None:continue
                dx,dy,angle,scale,opacity,cx,cy=pose;p.save()
                try:
                    p.setOpacity(base_alpha*opacity);p.translate(dx+cx,dy+cy);p.rotate(angle);p.scale(scale,scale);p.translate(-cx,-cy);p.drawImage(rect,img)
                finally:p.restore()
        else:
            p.setOpacity(base_alpha);p.drawImage(QPointF(0,0),full)
        _burst(p,t,base_alpha)
        if SHINE_START<t<SHINE_END:
            x,a=sheen(t);reflection.fill(Qt.GlobalColor.transparent);rp=QPainter(reflection)
            try:
                g=QLinearGradient(x-30,0,x+30,38);g.setColorAt(0,QColor(255,245,213,0));g.setColorAt(.42,QColor(255,233,168,140));g.setColorAt(.53,QColor(255,255,245,255));g.setColorAt(1,QColor(255,245,213,0))
                rp.fillRect(reflection.rect(),QBrush(g));rp.setCompositionMode(QPainter.CompositionMode.CompositionMode_DestinationIn);rp.drawImage(0,0,mask)
            finally:rp.end()
            p.setOpacity(base_alpha*a);p.drawImage(QPointF(0,0),reflection)
        if LOCK<=t<LOCK+400:
            # Undo only the recoil transform: pressure fronts propagate in the HUD frame.
            p.save()
            try:
                p.translate(217.5,227.5);p.scale(1/kx,1/ky);p.translate(0,-y);p.translate(-217.5,-227.5)
                _rings(p,t,base_alpha)
            finally:p.restore()
    finally:p.restore()
