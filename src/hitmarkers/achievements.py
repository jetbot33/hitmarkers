# -*- coding: utf-8 -*-

# Hitmarkers Add-on for Anki
#
# Copyright (C) 2017-2024  Aristotelis P. <https://glutanimate.com/>
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU Affero General Public License as
# published by the Free Software Foundation, either version 3 of the
# License, or (at your option) any later version, with the additions
# listed at the end of the license file that accompanied this program.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU Affero General Public License for more details.
#
# You should have received a copy of the GNU Affero General Public License
# along with this program.  If not, see <https://www.gnu.org/licenses/>.
#
# NOTE: This program is subject to certain additional terms pursuant to
# Section 7 of the GNU Affero General Public License.  You should have
# received a copy of these additional terms immediately following the
# terms and conditions of the GNU Affero General Public License that
# accompanied this program.
#
# If not, please request a copy through one of the means of contact
# listed here: <https://glutanimate.com/contact/>.
#
# Any modifications to this file must keep this entire header intact.

"""Independent, procedural forged-gold progression notifications."""

from collections import deque
from math import cos, sin, pi, sqrt

from aqt.qt import (
    QBrush, QColor, QElapsedTimer, QFont, QFontMetricsF, QLinearGradient,
    QPainter, QPainterPath, QPen, QPointF, QRadialGradient, QRectF, Qt,
    QTimer, QWidget,
)

from .rank_art import paint_rank, paint_banner_sheen, RANK_INDEX

DURATIONS = {"promoted": 3500, "recovered": 3500, "prestige": 4500,
             "master": 4800, "immortal": 5200}
EXIT_DURATIONS = {"promoted": 400, "recovered": 400, "prestige": 450,
                  "master": 500, "immortal": 500}
AWARD_TEXT = {
    "promoted": ("RECRUIT", "CARD LEARNED"),
    "recovered": ("RECOVERED", "CARD RELEARNED"),
    "prestige": ("OPERATOR", "CARD PROFICIENCY"),
    "master": ("SPECIALIST", "KNOWLEDGE HONED"),
    "immortal": ("ELITE", "CARD MASTERED"),
}
MAX_PENDING = 4
_active = None
_pending = deque(maxlen=MAX_PENDING)

# The bounding box includes the entire burst and slide, not just the panel.
HUD_WIDTH, HUD_HEIGHT = 400, 196
PANEL_X, PANEL_Y = 32, 42
OUTER_RADIUS, INNER_RADIUS = 46, 39
# (half-width, half-height, shoulder y, vertical pitch, count).
# The polygons have symmetric vertical bounds, but a point-up hexagon does
# not provide equal clearance to the top and bottom chevron wings. Balance
# the actual sloping-edge clearance instead of centering the bounding box.
PROMOTED_GEOMETRY = (29, 14, 1, 19, 2)
PRESTIGE_GEOMETRY = (20, 9, 1, 12.5, 3)
PRESTIGE_CENTER_Y = -3.0  # Slight downward optical adjustment from the equal-clearance position.


def _curve(t, frames):
    for (a, x), (b, y) in zip(frames, frames[1:]):
        if t <= b:
            return x + (y - x) * max(0.0, (t - a) / (b - a))
    return frames[-1][1]


def _unit(x):
    return max(0.0, min(1.0, x))


def _ease(x):
    return 1 - (1 - _unit(x)) ** 3


def _path(points):
    p = QPainterPath()
    p.moveTo(*points[0])
    for point in points[1:]:
        p.lineTo(*point)
    p.closeSubpath()
    return p


def _vertices(radius):
    return [(radius * sin(i * pi / 3), -radius * cos(i * pi / 3))
            for i in range(6)]


def _hex(radius):
    return _path(_vertices(radius))


def _chevron_points(geometry, y):
    w, h, shoulder, _, _ = geometry
    thickness = h - shoulder
    return [(-w, y + shoulder), (0, y - h), (w, y + shoulder),
            (w, y + h), (0, y - h + thickness), (-w, y + h)]


def _stack_centers(geometry):
    pitch, count = geometry[3:]
    return [(count - 1 - 2 * i) * pitch / 2 for i in range(count)]


def _gold(prestige, y0=-45, y1=45):
    g = QLinearGradient(-24, y0, 23, y1)
    stops = (
        (0.0, "#FFF2C9"), (0.19, "#EBC26F"), (0.42, "#AB7626"),
        (0.58, "#F7D891"), (0.78, "#C99A43"), (1.0, "#80591D"),
    )
    for pos, color in stops:
        g.setColorAt(pos, QColor(color))
    if not prestige:
        g.setColorAt(0.0, QColor("#F3DCAB"))
    return QBrush(g)


def _stroke(p, path, brush, width):
    p.setBrush(Qt.BrushStyle.NoBrush)
    pen = QPen(brush, width)
    pen.setJoinStyle(Qt.PenJoinStyle.MiterJoin)
    pen.setCapStyle(Qt.PenCapStyle.FlatCap)
    p.setPen(pen)
    p.drawPath(path)


def _frame(p, radius, width, t, start, alpha, brush):
    """Six separate metal segments travel inward and lock into a closed ring."""
    settle = start + 155
    if t >= settle:
        p.setOpacity(alpha)
        _stroke(p, _hex(radius), brush, width)
        return
    vertices = _vertices(radius)
    pen = QPen(brush, width)
    pen.setCapStyle(Qt.PenCapStyle.FlatCap)
    p.setPen(pen)
    p.setBrush(Qt.BrushStyle.NoBrush)
    for i, a in enumerate(vertices):
        b = vertices[(i + 1) % 6]
        u = _unit((t - start - (i % 3) * 15) / 125)
        if not u:
            continue
        mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        length = sqrt(mx * mx + my * my)
        offset = _curve(u, ((0, 15), (0.77, -0.8), (1, 0)))
        # Shrink the segment while it travels; its endpoints meet at lock.
        span = 0.62 + 0.38 * _ease(u)
        dx, dy = mx / length * offset, my / length * offset
        p.setOpacity(alpha * _ease(u))
        p.drawLine(QPointF(mx + (a[0] - mx) * span + dx,
                           my + (a[1] - my) * span + dy),
                   QPointF(mx + (b[0] - mx) * span + dx,
                           my + (b[1] - my) * span + dy))


class AchievementEffect(QWidget):
    """Mouse-transparent HUD; each instance owns its timer and completion."""

    def __init__(self, parent, kind, finished):
        super().__init__(parent)
        self.kind = kind
        self.prestige = kind == "prestige"
        self.duration = DURATIONS[kind]
        self.finished = finished
        self.hud_scale = 1.0
        self.recovered_art = None
        self.specialist_art = None
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setAutoFillBackground(False)
        self.clock = QElapsedTimer()
        self.timer = QTimer(self)
        self.timer.setTimerType(Qt.TimerType.PreciseTimer)
        self.timer.setInterval(8)
        self.timer.timeout.connect(self.tick)

    def position(self):
        parent = self.parentWidget()
        if parent is None:
            return
        scale = max(0.01, min(1.0, (parent.width() - 16) / HUD_WIDTH,
                              (parent.height() - 16) / HUD_HEIGHT))
        w, h = round(HUD_WIDTH * scale), round(HUD_HEIGHT * scale)
        top = min(48, max(0, parent.height() - h - 8))
        self.setGeometry(max(0, parent.width() - w - 8), top, w, h)
        self.hud_scale = scale

    def start(self):
        if self.kind == "recovered":
            try:
                from .recovered_art import get_art
                self.recovered_art = get_art()
            except Exception as exc:
                print("Hitmarkers RECOVERED art unavailable:", type(exc).__name__)
        if self.kind == "master":
            try:
                from .specialist_native import get_art
                self.specialist_art = get_art()
            except Exception as exc:
                print("Hitmarkers SPECIALIST art unavailable:", type(exc).__name__)
        self.position()
        self.clock.start()
        self.show()
        self.raise_()
        self.update()
        self.timer.start()

    def stop(self):
        self.timer.stop()
        self.hide()
        self.deleteLater()

    def tick(self):
        if self.clock.elapsed() >= self.duration or self.parentWidget() is None:
            self.stop()
            self.finished(self)
            return
        self.position()
        self.raise_()
        self.update()

    def paintEvent(self, event):
        if not self.clock.isValid():
            return
        t = min(self.duration, self.clock.elapsed())
        d = self.duration
        # Keep impact and assembly at their original speed. Extend the
        # fully visible confirmation hold and give the exit a gentle fade.
        exit_start = d - EXIT_DURATIONS[self.kind]
        alpha = _curve(t, ((0, 0), (70, 1), (exit_start, 1), (d, 0)))
        offset = _curve(t, ((0, 38), (85, -5), (160, 0),
                            (exit_start, 0), (d, 12)))
        p = QPainter(self)
        try:
            p.setRenderHint(QPainter.RenderHint.Antialiasing)
            p.setRenderHint(QPainter.RenderHint.TextAntialiasing)
            p.scale(self.hud_scale, self.hud_scale)
            if self.recovered_art is not None:
                from .recovered_art import paint_hud
                p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
                paint_hud(p, self.recovered_art, t)
                return
            if self.specialist_art is not None:
                from .specialist_native import paint_hud
                paint_hud(p, self.specialist_art, t)
                return
            p.translate(PANEL_X + offset, PANEL_Y)
            self.paint_panel(p, t, alpha)
        finally:
            p.end()

    def paint_panel(self, p, t, alpha):
        p.setOpacity(alpha)
        panel = _path([(20, 0), (304, 0), (318, 14), (318, 86),
                       (304, 100), (0, 100), (0, 20)])
        bg = QLinearGradient(0, 0, 318, 0)
        bg.setColorAt(0, QColor(39, 36, 29, 211))
        bg.setColorAt(0.45, QColor(24, 26, 29, 240))
        bg.setColorAt(1, QColor(15, 17, 20, 247))
        p.fillPath(panel, QBrush(bg))
        edge = QLinearGradient(0, 0, 318, 100)
        edge.setColorAt(0, QColor(160, 133, 82, 95))
        edge.setColorAt(0.55, QColor(190, 155, 89, 155))
        edge.setColorAt(1, QColor("#F5D58F"))
        _stroke(p, panel, QBrush(edge), 1.0)
        width = 3 if self.kind in ("prestige", "master", "immortal") else 2
        p.fillRect(QRectF(313, 19, width, 62), QColor("#D5AD57"))

        p.save()
        p.translate(63, 50)
        if self.kind in RANK_INDEX:
            paint_rank(p, self.kind, t)
        else:
            self.paint_insignia(p, t, alpha)
        p.restore()

        text_ease = _ease((t - 60) / 130)
        p.save()
        p.translate(8 * (1 - text_ease), 0)
        p.setOpacity(alpha * text_ease)
        heading, subtitle = AWARD_TEXT[self.kind]
        for text, size, spacing, y, color in (
            (heading, 23, 1.0, 44, "#F7D998"),
            (subtitle, 11, 1.2, 65, "#D3BE96"),
        ):
            font = QFont()
            font.setPixelSize(size)
            font.setBold(True)
            font.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, spacing)
            # Account for platform font substitution without clipping text.
            while QFontMetricsF(font).horizontalAdvance(text) > 174 and size > 8:
                size -= 1
                font.setPixelSize(size)
            p.setFont(font)
            p.setPen(QColor(color))
            p.drawText(QPointF(123, y), text)
        p.setPen(QPen(QBrush(edge), 0.8))
        p.drawLine(QPointF(123, 77), QPointF(123 + 171 * _ease((t - 170) / 170), 77))
        p.restore()
        if self.kind in RANK_INDEX:
            paint_banner_sheen(p, self.kind, t, alpha, panel)

    def paint_insignia(self, p, t, alpha):
        prestige = self.prestige
        geometry = PRESTIGE_GEOMETRY if prestige else PROMOTED_GEOMETRY
        glow_end = 560 if prestige else 300
        glow = _curve(t, ((0, 0), (85, 0.8 if prestige else 0.55), (glow_end, 0)))
        if glow > 0:
            p.setOpacity(alpha * glow)
            radius = _curve(t, ((0, 38), (100, 57), (glow_end, 78)))
            g = QRadialGradient(0, 0, radius)
            g.setColorAt(0, QColor(255, 223, 153, 132))
            g.setColorAt(1, QColor(213, 173, 87, 0))
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QBrush(g))
            p.drawEllipse(QPointF(0, 0), radius, radius)

        # Both rings finish assembling at 410 ms; the burst confirms that lock.
        if prestige and 410 <= t < 855:
            u = (t - 410) / 445
            radius = 46 + 32 * _ease(u)
            p.setOpacity(alpha * _curve(u, ((0, 0.9), (0.25, 0.55), (1, 0))))
            _stroke(p, _hex(radius), QBrush(QColor("#F5D58F")), 1.5)
            p.setPen(QPen(QColor("#E8BD68"), 1.2))
            for i in range(6):
                a = i * pi / 3
                p.drawLine(QPointF((radius + 2) * sin(a), -(radius + 2) * cos(a)),
                           QPointF((radius + 5) * sin(a), -(radius + 5) * cos(a)))

        p.save()
        punch = _curve(t, ((0, 1.18), (72, 1.12), (125, 0.95),
                           (190, 1.035), (240, 1)))
        p.scale(punch, punch)
        if prestige:
            # The chevrons finish their rise before the frame locks.
            p.setOpacity(alpha * _ease((t - 225) / 130) * 0.9)
            p.fillPath(_hex(OUTER_RADIUS), QColor(26, 23, 17))
            p.setOpacity(alpha)
            # The fill is painted behind the chevrons; the rings never overlap them.
            _frame(p, OUTER_RADIUS, 3.6, t, 235, alpha, _gold(True))
            _frame(p, INNER_RADIUS, 1.1, t, 255, alpha,
                   QBrush(QColor("#DBB56A")))

        combined = QPainterPath()
        for i, center in enumerate(_stack_centers(geometry)):
            u = _unit((t - (25 + i * 44)) / 100)
            if u <= 0:
                continue
            rise = _curve(u, ((0, 14), (0.65, -2.2), (1, 0)))
            y = center + rise + (PRESTIGE_CENTER_Y if prestige else 0.0)
            w, h, shoulder = geometry[:3]
            thickness = h - shoulder
            points = _chevron_points(geometry, y)
            chevron = _path(points)
            p.setOpacity(alpha * _ease(u))
            p.fillPath(_path([(x, yy + 1.1) for x, yy in points]), QColor("#503515"))
            p.fillPath(chevron, _gold(prestige, y - h, y + h))
            _stroke(p, chevron, QBrush(QColor("#EBCB8A")), 0.65)
            bevel = min(2.3, thickness * 0.25)
            p.fillPath(_path([points[0], points[1], points[2],
                              (w - bevel, y + shoulder + bevel),
                              (0, y - h + bevel), (-w + bevel, y + shoulder + bevel)]),
                       QColor("#FFEBC0"))
            p.fillPath(_path([points[3], points[4], points[5],
                              (-w + bevel, y + h - bevel),
                              (0, y - h + thickness - bevel), (w - bevel, y + h - bevel)]),
                       QColor(105, 65, 17, 195))
            combined.addPath(chevron)

        # One celebratory sweep for each rank. Prestige earns a second,
        # softer reflection during its hold; neither badge loops or pulses.
        shine_passes = ((420, 340, 0.85), (1800, 550, 0.32)) if prestige else (
            (170, 260, 0.85),
        )
        for shine_start, shine_length, peak in shine_passes:
            if not shine_start <= t <= shine_start + shine_length:
                continue
            u = (t - shine_start) / shine_length
            p.save()
            p.setOpacity(alpha * _curve(u, ((0, 0), (0.35, peak), (1, 0))))
            p.setClipPath(combined)
            x = -65 + 130 * u
            shine = QLinearGradient(x - 12, -40, x + 12, 40)
            shine.setColorAt(0, QColor(255, 249, 223, 0))
            shine.setColorAt(0.5, QColor(255, 249, 223, 230))
            shine.setColorAt(1, QColor(255, 249, 223, 0))
            p.fillRect(QRectF(-65, -65, 130, 130), QBrush(shine))
            p.restore()
        p.restore()


def clear_achievements():
    """Cancel reviewer awards and discard stale queued notifications."""
    global _active
    _pending.clear()
    if _active is not None:
        widget, _active = _active, None
        widget.stop()


def _finished(widget):
    global _active
    if _active is not widget:
        return
    _active = None
    if _pending:
        parent, kind = _pending.popleft()
        show_achievement(parent, kind)


def show_achievement(parent, kind):
    """Queue awards independently of ordinary hitmarkers, with bounded backlog."""
    global _active
    if parent is None or kind not in DURATIONS:
        return
    if _active is not None:
        _pending.append((parent, kind))
        return
    _active = AchievementEffect(parent, kind, _finished)
    _active.start()
