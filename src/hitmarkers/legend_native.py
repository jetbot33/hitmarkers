"""Native Qt candidate. Call warmup() before reviewing; call paint_legend from paint_special.
Use the existing outer HUD alpha, position and title; do not add a second timer.
"""
from pathlib import Path
import json
from aqt.qt import QImage, QPainter, QLinearGradient, QColor, QBrush, QPen, QRectF, QPointF, Qt
import logging
from time import perf_counter_ns
_log = logging.getLogger(__name__)
from .legend_motion import clamp,smooth,part_pose,impact,sheen,particles
ASSETS=Path(__file__).with_name('legend_assets')
_cache=None
_failed=False
_preload_ms=None

def warmup():
    global _cache, _preload_ms
    if _cache is None:
        started=perf_counter_ns()
        m=json.loads((ASSETS/'motion.json').read_text())
        def load(name):
            i=QImage(str(ASSETS/name)).convertToFormat(QImage.Format.Format_ARGB32_Premultiplied)
            if i.isNull():raise ValueError('Missing Worldbreaker cache: '+name)
            return i
        complete=load('complete.png'); mask=load('metal-mask.png')
        layers=[(p,load(p['file']),QRectF(p['box'][0],p['box'][1],p['box'][2]-p['box'][0],p['box'][3]-p['box'][1])) for p in m['parts']]
        reflection=QImage(complete.size(),QImage.Format.Format_ARGB32_Premultiplied)
        _cache=(complete,mask,layers,reflection)
        _preload_ms=(perf_counter_ns()-started)/1e6
    return _cache

def cache_metrics():
    if _cache is None:return None
    full,mask,layers,reflection=_cache
    return {"cold_prepare_ms":_preload_ms,"image_bytes":sum(i.sizeInBytes() for i in (full,mask,reflection,*[layer[1] for layer in layers]))}

def preload():
    """Warm decoded images before the first reward; failure cannot disable the add-on."""
    global _failed
    if _failed:return False
    try:
        warmup()
        return True
    except Exception:
        _failed=True
        _log.exception("Worldbreaker cache preload failed")
        return False

def paint_legend(p,t):
    if not 0<=t<4000:return
    if not preload():return
    full,mask,layers,reflection=_cache
    p.save()
    try:
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform,True)
        # 84 logical units tall, same envelope as existing retention medal faces.
        p.scale(84/455,84/455);p.translate(-217.5,-227.5)
        base_alpha=p.opacity()
        k=impact(t);p.translate(217.5,227.5);p.scale(k,k);p.translate(-217.5,-227.5)
        if t<1020:
            p.setOpacity(base_alpha*.9*smooth((t-180)/300))
            p.setPen(Qt.PenStyle.NoPen);p.setBrush(QColor('#121112'))
            p.drawEllipse(QPointF(217.5,250.25),152.25,145.6)
            for part,img,rect in layers:
                if t<part['start']:continue
                dx,dy,angle,scale,opacity=part_pose(part,t)
                p.save()
                try:
                    p.setOpacity(base_alpha*opacity);p.translate(dx+part['cx'],dy+part['cy']);p.rotate(angle);p.scale(scale,scale);p.translate(-part['cx'],-part['cy']);p.drawImage(rect,img)
                finally:p.restore()
        else:p.drawImage(QPointF(0,0),full)
        # Short, local shockwave and sparks; never a full-screen flash.
        q=(t-1020)/220
        if 0<=q<1:
            p.setOpacity(base_alpha*.4*smooth(q/.12)*(1-q)**2);pen=QPen(QColor('#f8d798'),2);p.setPen(pen);p.setBrush(Qt.BrushStyle.NoBrush);r=12+65*(1-(1-q)**2);p.drawEllipse(QPointF(219,178),r,r)
        p.setPen(Qt.PenStyle.NoPen);p.setBrush(QColor('#ffe4a8'))
        for x,y,s,a in particles(t):
            p.setOpacity(base_alpha*a);p.drawEllipse(QPointF(x,y),s,s)
        if 1120<t<1660:
            x,a=sheen(t);reflection.fill(Qt.GlobalColor.transparent)
            rp=QPainter(reflection)
            try:
                g=QLinearGradient(x-38,0,x+38,38);g.setColorAt(0,QColor(255,245,213,0));g.setColorAt(.5,QColor(255,245,213,235));g.setColorAt(1,QColor(255,245,213,0));rp.fillRect(reflection.rect(),QBrush(g));rp.setCompositionMode(QPainter.CompositionMode.CompositionMode_DestinationIn);rp.drawImage(0,0,mask)
            finally:rp.end()
            p.setOpacity(base_alpha*a);p.drawImage(QPointF(0,0),reflection)
    finally:p.restore()
