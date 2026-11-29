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

"""Animated FPS-inspired review effects, added in the unofficial fork (2026-11-28)."""

from aqt.qt import (
    QBrush, QColor, QElapsedTimer, QLinearGradient, QPainter, QPen, QPixmap,
    QPointF, QRectF, Qt, QTimer, QWidget,
)

# duration (ms), nominal size (Qt logical px), color, line thickness, impact scale
STYLES = {
    1: (240, 64, "#EF3542", 4.0, 1.0),
    2: (140, 60, "#D6A14B", 3.0, 1.05),
    3: (180, 80, "#8FE6A8", 4.0, 1.13),
    4: (280, 104, "#389BFF", 7.0, 1.20),
}

_SIZE_KEYS = {2: "hard_size", 3: "good_size", 4: "easy_size"}
_EASY_OUTER_COLOR = "#83C7FF"


def _interpolate(t, frames):
    """Piecewise-linear keyframes, evaluated against elapsed time."""
    for (t0, v0), (t1, v1) in zip(frames, frames[1:]):
        if t <= t1:
            return v0 + (v1 - v0) * max(0.0, (t - t0) / (t1 - t0))
    return frames[-1][1]



def hitmarker_size(ease, settings=None):
    default = STYLES[ease][1]
    key = _SIZE_KEYS.get(ease)
    if key is None:
        return default
    value = (settings or {}).get(key, default)
    # Reject invalid values instead of breaking reviews.
    if type(value) is not int or not 16 <= value <= 256:
        return default
    return value


_overlay = None


def close_effect():
    global _overlay
    if _overlay is not None:
        overlay, _overlay = _overlay, None
        overlay.timer.stop()
        overlay.hide()
        overlay.deleteLater()


class ReviewEffect(QWidget):
    def __init__(self, parent, ease, custom_image=None, settings=None):
        super().__init__(parent)
        self.ease = ease
        self.duration, self.size, self.color, self.thickness, self.peak = STYLES[ease]
        self.size = hitmarker_size(ease, settings)
        self.pixmap = QPixmap(custom_image) if custom_image else QPixmap()
        if ease == 4 and not self.pixmap.isNull():
            # Preserve the original single-pulse behavior for custom images.
            self.duration = 220
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setAutoFillBackground(False)
        self.setGeometry(parent.rect())
        self.clock = QElapsedTimer()
        self.timer = QTimer(self)
        self.timer.setTimerType(Qt.TimerType.PreciseTimer)
        self.timer.setInterval(16)
        self.timer.timeout.connect(self.tick)

    def start(self):
        self.clock.start()
        self.show()
        self.raise_()
        self.update()
        self.timer.start()

    def tick(self):
        parent = self.parentWidget()
        if parent is None or self.clock.elapsed() >= self.duration:
            close_effect()
            return
        if self.geometry() != parent.rect():
            self.setGeometry(parent.rect())
        self.raise_()
        self.update()

    def paintEvent(self, event):
        if not self.clock.isValid():
            return
        t = min(1.0, self.clock.elapsed() / self.duration)
        painter = QPainter(self)
        try:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
            if self.ease == 1 and self.pixmap.isNull():
                self.paint_damage(painter, t)
            elif self.ease == 4 and self.pixmap.isNull():
                self.paint_critical(painter, t)
            else:
                self.paint_hit(painter, t)
        finally:
            painter.end()

    def paint_damage(self, painter, t):
        # A single peripheral flash, with transparent center and no screen shake.
        w, h = self.width(), self.height()
        depth = min(72.0, min(w, h) * 0.14)
        if depth <= 0:
            return
        painter.setOpacity(0.82 * (1.0 - t) ** 1.25)
        edges = (
            (QRectF(0, 0, w, depth), (0, 0, 0, depth)),
            (QRectF(0, h - depth, w, depth), (0, h, 0, h - depth)),
            (QRectF(0, 0, depth, h), (0, 0, depth, 0)),
            (QRectF(w - depth, 0, depth, h), (w, 0, w - depth, 0)),
        )
        for rect, coords in edges:
            gradient = QLinearGradient(*coords)
            gradient.setColorAt(0.0, QColor(239, 53, 66, 205))
            gradient.setColorAt(0.35, QColor(193, 25, 40, 100))
            gradient.setColorAt(1.0, QColor(193, 25, 40, 0))
            painter.fillRect(rect, QBrush(gradient))

    def paint_critical(self, painter, t):
        # Heavy critical hit with a luminous impact, sharp inner recoil,
        # and rapidly ejecting outer segments that decelerate as they fade.
        core_scale = _interpolate(t, ((0.0, 1.16), (0.14, 0.92),
                                      (0.31, 1.0), (0.43, 1.0),
                                      (1.0, 0.98)))
        outer_scale = _interpolate(t, ((0.0, 0.99), (0.14, 1.24),
                                       (0.38, 1.43), (1.0, 1.52)))
        core_alpha = _interpolate(t, ((0.0, 1.0), (0.43, 1.0), (1.0, 0.0)))
        outer_alpha = _interpolate(t, ((0.0, 1.0), (0.14, 1.0),
                                       (0.38, 0.68), (1.0, 0.0)))
        # Blend the core itself from luminous blue to its normal color.
        # This ensures the flash is visible, rather than hidden by another stroke.
        flash = _interpolate(t, ((0.0, 1.0), (0.14, 0.0), (1.0, 0.0)))
        normal = QColor(self.color)
        bright = QColor("#8BCBFF")
        core_color = QColor(
            round(normal.red() + (bright.red() - normal.red()) * flash),
            round(normal.green() + (bright.green() - normal.green()) * flash),
            round(normal.blue() + (bright.blue() - normal.blue()) * flash),
        )
        painter.translate(self.width() / 2.0, self.height() / 2.0)
        self.paint_diagonals(painter, 0.40, 0.52, outer_scale,
                             outer_alpha, _EASY_OUTER_COLOR, 5.0)
        self.paint_diagonals(painter, 0.10, 0.34, core_scale,
                             core_alpha, core_color, self.thickness)

    def paint_diagonals(self, painter, near, far, scale, opacity, color, width):
        painter.save()
        try:
            painter.setOpacity(opacity)
            painter.scale(scale, scale)
            a, b = self.size * near, self.size * far
            for ink, line_width in ((QColor(18, 20, 24, 190), width + 1.5),
                                    (QColor(color), width)):
                pen = QPen(ink)
                pen.setWidthF(line_width)
                pen.setCapStyle(Qt.PenCapStyle.FlatCap)
                painter.setPen(pen)
                for sx, sy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
                    painter.drawLine(QPointF(sx * a, sy * a),
                                     QPointF(sx * b, sy * b))
        finally:
            painter.restore()

    def paint_hit(self, painter, t):
        # Instant impact, short settle, then fade. No delay to the reviewer.
        pulse = 1.0 + (self.peak - 1.0) * max(0.0, 1.0 - t / 0.23)
        fade = 1.0 if t <= 0.38 else max(0.0, (1.0 - t) / 0.62)
        painter.setOpacity(fade)
        painter.translate(self.width() / 2.0, self.height() / 2.0)
        painter.scale(pulse, pulse)

        if not self.pixmap.isNull():
            w = float(self.size)
            h = w * self.pixmap.height() / self.pixmap.width()
            painter.drawPixmap(QRectF(-w / 2, -h / 2, w, h),
                               self.pixmap, QRectF(self.pixmap.rect()))
            return

        # Four crisp diagonal arms for the standard hit effect.
        r = self.size * 0.43
        inner = r * 0.31
        lines = [
            (-r, -r, -inner, -inner), (r, -r, inner, -inner),
            (-r, r, -inner, inner), (r, r, inner, inner),
        ]
        # Subtle dark outline keeps hitmarkers visible on light-mode cards.
        for x1, y1, x2, y2 in lines:
            width = self.thickness
            for color, line_width in ((QColor(18, 20, 24, 190), width + 1.5),
                                      (QColor(self.color), width)):
                pen = QPen(color)
                pen.setWidthF(line_width)
                pen.setCapStyle(Qt.PenCapStyle.FlatCap)
                painter.setPen(pen)
                painter.drawLine(QPointF(x1, y1), QPointF(x2, y2))


def show_effect(parent, ease, custom_image=None, settings=None):
    global _overlay
    close_effect()
    if ease not in STYLES:
        return
    _overlay = ReviewEffect(parent, ease, custom_image, settings)
    _overlay.start()
