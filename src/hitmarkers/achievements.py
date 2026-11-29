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

"""Independent animated progression notifications for the unofficial fork."""

from collections import deque
from math import cos, sin, pi

from aqt.qt import (
    QBrush, QColor, QElapsedTimer, QFont, QLinearGradient, QPainter,
    QPainterPath, QPen, QPointF, QRadialGradient, QRectF, Qt, QTimer, QWidget,
)


DURATIONS = {"promoted": 1200, "prestige": 1600}
_active = None
_pending = deque()


def _curve(t, frames):
    for (a, x), (b, y) in zip(frames, frames[1:]):
        if t <= b:
            return x + (y - x) * max(0.0, (t - a) / (b - a))
    return frames[-1][1]


def _path(points):
    p = QPainterPath()
    p.moveTo(*points[0])
    for point in points[1:]:
        p.lineTo(*point)
    p.closeSubpath()
    return p


def _hex(radius):
    return _path([(radius * sin(i * pi / 3), -radius * cos(i * pi / 3))
                  for i in range(6)])


def _gold(prestige):
    g = QLinearGradient(-22, -34, 25, 35)
    for pos, color in ((0.0, "#FFF3C8"), (0.22, "#E7BF6A"),
                       (0.43, "#A87C36"), (0.65, "#F4D58B"),
                       (1.0, "#B0873F")):
        g.setColorAt(pos, QColor(color))
    if not prestige:
        g.setColorAt(0.0, QColor("#EED6A0"))
    return QBrush(g)


def _stroke(p, path, brush, width):
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.setPen(QPen(brush, width))
    p.drawPath(path)


class AchievementEffect(QWidget):
    """A mouse-transparent top-right HUD with an independent lifetime."""

    def __init__(self, parent, kind, finished):
        super().__init__(parent)
        self.kind = kind
        self.prestige = kind == "prestige"
        self.duration = DURATIONS[kind]
        self.finished = finished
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
        # Logical-pixel dimensions: enough room for the burst outside the badge.
        scale = min(1.0, max(0.25, (parent.width() - 32) / 350.0),
                    max(0.25, (parent.height() - 32) / 200.0))
        w, h = round(350 * scale), round(160 * scale)
        top = min(64, max(8, parent.height() - h - 8))
        self.setGeometry(max(0, parent.width() - w - 16), top, w, h)
        self.hud_scale = scale

    def start(self):
        self.position()
        self.clock.start()
        self.show()
        self.raise_()
        self.update()
        self.timer.start()

    def tick(self):
        if self.clock.elapsed() >= self.duration or self.parentWidget() is None:
            self.timer.stop()
            self.hide()
            self.finished(self)
            self.deleteLater()
            return
        self.position()
        self.raise_()
        self.update()

    def paintEvent(self, event):
        if not self.clock.isValid():
            return
        t = min(self.duration, self.clock.elapsed())
        d = self.duration
        alpha = _curve(t, ((0, 0), (100, 1), (d - 220, 1), (d, 0)))
        offset = _curve(t, ((0, 48), (100, -5), (180, 0),
                            (d - 220, 0), (d, 17)))
        p = QPainter(self)
        try:
            p.setRenderHint(QPainter.RenderHint.Antialiasing)
            p.setRenderHint(QPainter.RenderHint.TextAntialiasing)
            p.scale(self.hud_scale, self.hud_scale)
            p.translate(20 + offset, 26)
            self.paint_panel(p, t, alpha)
        finally:
            p.end()

    def paint_panel(self, p, t, alpha):
        # Angular, translucent backing keeps typography readable in light/dark mode.
        p.setOpacity(alpha)
        panel = _path([(22, 0), (310, 0), (310, 100), (0, 100), (0, 22)])
        bg = QLinearGradient(0, 0, 310, 0)
        bg.setColorAt(0, QColor(36, 35, 31, 150))
        bg.setColorAt(0.55, QColor(21, 23, 25, 239))
        bg.setColorAt(1, QColor(17, 19, 21, 247))
        p.fillPath(panel, QBrush(bg))
        edge = QLinearGradient(0, 0, 310, 0)
        edge.setColorAt(0, QColor(213, 173, 87, 0))
        edge.setColorAt(0.65, QColor(213, 173, 87, 115))
        edge.setColorAt(1, QColor("#F5D58F"))
        _stroke(p, panel, QBrush(edge), 1.0)
        p.fillRect(QRectF(307, 11, 3, 78), QColor("#D5AD57"))

        p.save()
        p.translate(63, 50)
        self.paint_insignia(p, t, alpha)
        p.restore()

        text_t = max(0.0, min(1.0, (t - 65) / 155))
        text_ease = 1 - (1 - text_t) ** 3
        p.save()
        p.translate(12 * (1 - text_ease), 0)
        p.setOpacity(alpha * text_ease)
        title = QFont()
        title.setPixelSize(22)
        title.setBold(True)
        title.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 1.1)
        p.setFont(title)
        p.setPen(QColor("#F5D58F"))
        p.drawText(QPointF(123, 44), "PRESTIGE" if self.prestige else "PROMOTED")
        sub = QFont()
        sub.setPixelSize(11)
        sub.setBold(True)
        sub.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 1.3)
        p.setFont(sub)
        p.setPen(QColor("#C4B18B"))
        p.drawText(QPointF(124, 65), "CARD MASTERED" if self.prestige else "CARD LEARNED")
        p.setPen(QPen(QBrush(edge), 1.0))
        p.drawLine(QPointF(124, 77), QPointF(292, 77))
        p.restore()

    def paint_insignia(self, p, t, alpha):
        glow_end = 500 if self.prestige else 310
        glow = _curve(t, ((0, 0), (glow_end * 0.2, 1 if self.prestige else 0.7),
                          (glow_end, 0)))
        if glow > 0:
            p.setOpacity(alpha * glow)
            radius = _curve(t, ((0, 40), (100, 55), (glow_end, 76)))
            g = QRadialGradient(0, 0, radius)
            g.setColorAt(0, QColor(255, 226, 162, 145))
            g.setColorAt(1, QColor(213, 173, 87, 0))
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QBrush(g))
            p.drawEllipse(QPointF(0, 0), radius, radius)

        if self.prestige and 100 <= t <= 520:
            u = t - 100
            burst_scale = _curve(u, ((0, 0.78), (118, 1.18), (420, 1.58)))
            burst_alpha = _curve(u, ((0, 0.95), (118, 0.60), (420, 0)))
            p.save()
            p.setOpacity(alpha * burst_alpha)
            p.scale(burst_scale, burst_scale)
            brush = QBrush(QColor("#F5D58F"))
            _stroke(p, _hex(44), brush, 1.5)
            p.setPen(QPen(brush, 1.6))
            for i in range(6):
                a = i * pi / 3
                p.drawLine(QPointF(49 * sin(a), -49 * cos(a)),
                           QPointF(57 * sin(a), -57 * cos(a)))
            p.restore()

        badge_scale = _curve(t, ((0, 1.55), (73, 0.93), (139, 1.045), (220, 1)))
        p.save()
        p.scale(badge_scale, badge_scale)
        gold = _gold(self.prestige)
        if self.prestige:
            h = max(0, t - 30)
            hex_alpha = _curve(h, ((0, 0), (136, 1), (210, 1)))
            hex_scale = _curve(h, ((0, 1.45), (136, 0.96), (210, 1)))
            p.save()
            p.setOpacity(alpha * hex_alpha)
            p.scale(hex_scale, hex_scale)
            p.fillPath(_hex(40), QColor(196, 154, 82, 14))
            _stroke(p, _hex(40), gold, 3.2)
            _stroke(p, _hex(35), QBrush(QColor(213, 173, 87, 105)), 0.8)
            p.restore()

        # The full chevron stack is centered at (0, 0) in the hexagon.
        p.save()
        chevron_scale = 0.84 if self.prestige else 1.02
        p.scale(chevron_scale, chevron_scale)
        combined = QPainterPath()
        for i, y in enumerate((18, 0, -18)):
            u = max(0, t - (15 + i * 30))
            opacity = min(1.0, u / 66.0)
            rise = _curve(u, ((0, 9), (66, -2), (110, 0)))
            y += rise
            chevron = _path([(-25, y + 4), (0, y - 13), (25, y + 4),
                             (25, y + 13), (0, y - 4), (-25, y + 13)])
            if opacity <= 0:
                continue
            p.setOpacity(alpha * opacity)
            p.fillPath(chevron, gold)
            _stroke(p, chevron, QBrush(QColor("#EAC675")), 0.5)
            combined.addPath(chevron)

        shine_start, shine_length = (180, 350) if self.prestige else (125, 240)
        if shine_start <= t <= shine_start + shine_length:
            u = (t - shine_start) / shine_length
            p.save()
            p.setOpacity(alpha * _curve(u, ((0, 0), (0.35, 0.85), (1, 0))))
            p.setClipPath(combined)
            x = -65 + 130 * u
            shine = QLinearGradient(x - 14, -40, x + 14, 40)
            shine.setColorAt(0, QColor(255, 249, 223, 0))
            shine.setColorAt(0.5, QColor(255, 249, 223, 230))
            shine.setColorAt(1, QColor(255, 249, 223, 0))
            p.fillRect(QRectF(-65, -65, 130, 130), QBrush(shine))
            p.restore()
        p.restore()
        p.restore()


def _finished(widget):
    global _active
    if _active is not widget:
        return
    _active = None
    if _pending:
        parent, kind = _pending.popleft()
        show_achievement(parent, kind)


def show_achievement(parent, kind):
    """Queue consecutive achievements; regular hitmarkers never cancel them."""
    global _active
    if parent is None or kind not in DURATIONS:
        return
    if _active is not None:
        _pending.append((parent, kind))
        return
    _active = AchievementEffect(parent, kind, _finished)
    _active.start()
