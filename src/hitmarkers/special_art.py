"""Compact, original vector special medals. No external assets or audio."""
from math import cos, sin, pi
from pathlib import Path
from PyQt6.QtSvg import QSvgRenderer
from aqt.qt import QColor, QBrush, QPen, QPainterPath, QLinearGradient, QPointF, QRectF, Qt

PALETTES = {
    "longshot": ("#FFF0C3", "#A48747", "#5A492F"),
    "comeback": ("#FFDAA2", "#C47B48", "#663822"),
    "timeless": ("#EDF8FF", "#91B2C4", "#455D70"),
    "deity": ("#FFF1CC", "#D7B57A", "#8867CD"),
}
LABELS = {
    "longshot": ("LONGSHOT", "AGAINST THE ODDS"),
    "comeback": ("COMEBACK", "AGAINST ADVERSITY"),
    "timeless": ("TIMELESS", "ENDURING KNOWLEDGE"),
    "deity": ("DEITY", "20-YEAR RETENTION"),
}

def polygon(points):
    path = QPainterPath()
    path.moveTo(*points[0])
    for point in points[1:]:
        path.lineTo(*point)
    path.closeSubpath()
    return path

def metal(colors):
    g = QLinearGradient(-24, -40, 22, 40)
    for pos, color in ((0, colors[0]), (.38, colors[1]), (.58, colors[0]), (1, colors[2])):
        g.setColorAt(pos, QColor(color))
    return QBrush(g)

_deity_renderer = None

def deity_renderer():
    """Cache the exact approved SVG; no raster fallback or external resources."""
    global _deity_renderer
    if _deity_renderer is None:
        renderer = QSvgRenderer(str(Path(__file__).with_name("deity.svg")))
        if not renderer.isValid():
            raise ValueError("Invalid packaged Deity vector")
        _deity_renderer = renderer
    return _deity_renderer

def paint_special(p, kind, t, alpha):
    colors = PALETTES[kind]
    brush = metal(colors)
    u = min(1., max(0., t / 220))
    scale = 1 + .13 * (1 - u) - .035 * sin(pi * u)
    p.save()
    p.scale(scale, scale)
    p.setOpacity(alpha * min(1., t / 90))
    if kind == "deity":
        try:
            deity_renderer().render(p, QRectF(-41, -42.025, 82, 84.05))
        finally:
            p.restore()
        return
    if kind == "comeback":
        outer = polygon([(-39,-30),(0,-43),(39,-30),(34,18),(0,43),(-34,18)])
    else:
        outer = polygon([(42*sin(i*pi/3),-42*cos(i*pi/3)) for i in range(6)])
    p.setPen(QPen(brush, 2.8))
    p.setBrush(QBrush(QColor("#171D23")))
    p.drawPath(outer)
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.setPen(QPen(QColor(colors[1]), .9))
    p.save()
    p.scale(.84,.84)
    p.drawPath(outer)
    p.restore()
    p.setPen(QPen(brush, 2.8))
    p.setBrush(Qt.BrushStyle.NoBrush)
    if kind == "longshot":
        p.drawEllipse(QRectF(-24,-24,48,48))
        p.setPen(QPen(QColor(colors[1]), 1.1))
        p.drawEllipse(QRectF(-15,-15,30,30))
        p.setPen(QPen(brush, 3.2))
        for i in range(4):
            p.save()
            p.rotate(90*i)
            p.drawLine(QPointF(0,-33),QPointF(0,-9))
            p.restore()
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(brush)
        p.drawPath(polygon([(0,-7),(7,0),(0,7),(-7,0)]))
    elif kind == "comeback":
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(brush)
        p.drawPath(polygon([(0,30),(-14,13),(-30,-7),(-11,-1),(-22,-22),(-5,-12),(0,-29),(5,-12),(22,-22),(11,-1),(30,-7),(14,13)]))
        p.setBrush(QBrush(QColor("#402A25")))
        p.drawPath(polygon([(0,-4),(9,10),(0,25),(-9,10)]))
        p.setBrush(brush)
        p.drawPath(polygon([(0,1),(4,10),(0,17),(-4,10)]))
    else:
        p.drawEllipse(QRectF(-30,-30,60,60))
        p.setPen(QPen(QColor(colors[1]),1.2))
        for i in range(12):
            p.save()
            p.rotate(i*30)
            p.drawLine(QPointF(0,-29),QPointF(0,-25))
            p.restore()
        p.setPen(QPen(brush,2.8))
        p.drawLine(QPointF(-14,-19),QPointF(14,-19))
        p.drawLine(QPointF(-14,19),QPointF(14,19))
        path=QPainterPath()
        path.moveTo(-12,-17)
        path.cubicTo(-12,-7,12,7,12,17)
        path.moveTo(12,-17)
        path.cubicTo(12,-7,-12,7,-12,17)
        p.drawPath(path)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(brush)
        p.drawPath(polygon([(-8,15),(0,7),(8,15)]))
    # A single brief reflection, never a looping glow.
    if 220 <= t <= 480:
        v=(t-220)/260
        p.save()
        p.setClipPath(outer)
        p.setOpacity(alpha*.24*sin(pi*v))
        x=-65+130*v
        g=QLinearGradient(x-9,-40,x+9,40)
        g.setColorAt(0,QColor(255,255,255,0))
        g.setColorAt(.5,QColor(255,255,255,200))
        g.setColorAt(1,QColor(255,255,255,0))
        p.fillRect(QRectF(-45,-45,90,90),QBrush(g))
        p.restore()
    p.restore()
