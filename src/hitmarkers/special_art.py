"""Compact, original vector special medals. No external assets or audio."""
from math import cos, sin, pi
from pathlib import Path
from xml.etree import ElementTree as ET
from copy import deepcopy
from PyQt6.QtSvg import QSvgRenderer
from aqt.qt import (QColor, QBrush, QPen, QPainterPath, QLinearGradient, QPointF,
                    QRectF, Qt, QPainter, QImage, QByteArray)

PALETTES = {
    "longshot": ("#FFF0C3", "#A48747", "#5A492F"),
    "comeback": ("#FFDAA2", "#C47B48", "#663822"),
    "timeless": ("#EDF8FF", "#91B2C4", "#455D70"),
    "monumental": ("#FFF4DC", "#D4B776", "#80602B"),
    "deity": ("#FFF1CC", "#D7B57A", "#8867CD"),
}
LABELS = {
    "longshot": ("LONGSHOT", "AGAINST THE ODDS"),
    "comeback": ("COMEBACK", "AGAINST ADVERSITY"),
    "timeless": ("TIMELESS", "ENDURING KNOWLEDGE"),
    "monumental": ("MONUMENTAL", "2-YEAR RETENTION"),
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
_deity_layers = None
_deity_mask = None

def deity_renderer():
    """Cache the exact approved SVG; no raster fallback or external resources."""
    global _deity_renderer
    if _deity_renderer is None:
        renderer = QSvgRenderer(str(Path(__file__).with_name("deity.svg")))
        if not renderer.isValid():
            raise ValueError("Invalid packaged Deity vector")
        _deity_renderer = renderer
    return _deity_renderer

def _deity_assets():
    """Preserve the SVG's original group order and view box for assembly."""
    global _deity_layers, _deity_mask
    if _deity_layers is None:
        root = ET.parse(Path(__file__).with_name("deity.svg")).getroot()
        ns = "{http://www.w3.org/2000/svg}"
        ET.register_namespace("", ns[1:-1])
        defs = root.find(ns + "defs")
        layers = []
        for child in root:
            if child.tag != ns + "g":
                continue
            layer = ET.Element(root.tag, root.attrib)
            layer.append(deepcopy(defs))
            layer.append(deepcopy(child))
            renderer = QSvgRenderer(QByteArray(ET.tostring(layer)))
            if not renderer.isValid():
                raise ValueError("Invalid Deity assembly layer")
            layers.append((child.attrib["id"], renderer))
        mask = QImage(320, 328, QImage.Format.Format_ARGB32_Premultiplied)
        mask.fill(Qt.GlobalColor.transparent)
        painter = QPainter(mask)
        try:
            deity_renderer().render(painter, QRectF(0, 0, 320, 328))
        finally:
            painter.end()
        _deity_layers, _deity_mask = layers, mask
    return _deity_layers, _deity_mask

def _ease(x):
    return 1 - (1 - max(0., min(1., x))) ** 3

def _paint_deity(p, t, alpha):
    rect = QRectF(-41, -42.025, 82, 84.05)
    p.save()
    try:
        p.setOpacity(alpha)
        if t < 420:
            layers, _ = _deity_assets()
            for name, renderer in layers:
                p.save()
                try:
                    if name == "halo":
                        u = _ease((t-50)/150)
                        p.scale(.91+.09*u, .91+.09*u)
                    elif name == "star":
                        u = _ease((t-130)/105)
                        # A brief controlled overshoot, then settle.
                        k = 1 + .12*sin(pi*max(0., min(1., (t-130)/270))) - .18*(1-u)
                        p.scale(k,k)
                    elif name in ("stairs", "finial"):
                        u = _ease((t-135)/190)
                        p.translate(0, (1-u)*4.5)
                    else:
                        u = _ease((t-90)/200)
                        p.translate(0, (1-u)*2)
                    p.setOpacity(alpha*u)
                    if u > 0:
                        renderer.render(p, rect)
                finally:
                    p.restore()
        else:
            deity_renderer().render(p, rect)
        if 460 <= t <= 970:
            _, mask = _deity_assets()
            u = (t-460)/510
            sheen = QImage(mask.size(), QImage.Format.Format_ARGB32_Premultiplied)
            sheen.fill(Qt.GlobalColor.transparent)
            q = QPainter(sheen)
            try:
                x = -105 + 530*u
                g = QLinearGradient(x-38, 0, x+38, 0)
                g.setColorAt(0, QColor(255,249,223,0))
                g.setColorAt(.5, QColor(255,249,223,220))
                g.setColorAt(1, QColor(255,249,223,0))
                q.fillRect(sheen.rect(), QBrush(g))
                q.setCompositionMode(QPainter.CompositionMode.CompositionMode_DestinationIn)
                q.drawImage(0,0,mask)
            finally:
                q.end()
            p.setOpacity(alpha*.35*sin(pi*u))
            p.drawImage(rect, sheen)
    finally:
        p.restore()

_monumental_renderer = None

def monumental_renderer():
    global _monumental_renderer
    if _monumental_renderer is None:
        renderer = QSvgRenderer(str(Path(__file__).with_name("monumental.svg")))
        if not renderer.isValid():
            raise ValueError("Invalid packaged Monumental vector")
        _monumental_renderer = renderer
    return _monumental_renderer

def paint_special(p, kind, t, alpha):
    if kind == "deity":
        _paint_deity(p, t, alpha)
        return
    if kind == "monumental":
        p.save()
        try:
            p.setOpacity(alpha * min(1., t / 90))
            monumental_renderer().render(p, QRectF(-42,-42,84,84))
        finally:
            p.restore()
        return
    colors = PALETTES[kind]
    brush = metal(colors)
    u = min(1., max(0., t / 220))
    scale = 1 + .13 * (1 - u) - .035 * sin(pi * u)
    p.save()
    p.scale(scale, scale)
    p.setOpacity(alpha * min(1., t / 90))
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
