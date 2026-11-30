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
    1: (400, 64, "#EF3542", 4.0, 1.0),
    2: (250, 60, "#D6A14B", 3.0, 1.05),
    3: (350, 80, "#8FE6A8", 4.0, 1.13),
    4: (450, 104, "#389BFF", 7.0, 1.20),
}

_SIZE_KEYS = {2: "hard_size", 3: "good_size", 4: "easy_size"}
_COLOR_KEYS = {1: "again_color", 2: "hard_color", 3: "good_color", 4: "easy_color"}
_COLOR_PRESETS = {
    1: {"crimson": "#EF3542"},
    2: {"amber": "#D6A14B"},
    3: {"pale_green": "#8FE6A8", "emerald_green": "#42D66B", "white": "#FFFFFF"},
    4: {"electric_blue": "#389BFF", "deep_blue": "#2979FF"},
}


def _hex_color(value):
    if (isinstance(value, str) and len(value) == 7 and value[0] == "#"
            and all(c in "0123456789abcdefABCDEF" for c in value[1:])):
        return value.upper()
    return None


def hitmarker_color(ease, settings=None):
    value = (settings or {}).get(_COLOR_KEYS[ease])
    if isinstance(value, str):
        value = value.strip()
        preset = _COLOR_PRESETS[ease].get(value.lower().replace(" ", "_").replace("-", "_"))
        return preset or _hex_color(value) or STYLES[ease][2]
    return STYLES[ease][2]


def hitmarker_scale(settings=None):
    value = (settings or {}).get("size_percent", 120)
    if type(value) not in (int, float) or not 25 <= value <= 250:
        return 1.2
    return value / 100.0


def _lighten(color, amount):
    c = QColor(color)
    return QColor(*(round(v + (255 - v) * amount)
                    for v in (c.red(), c.green(), c.blue())))


def easy_palette(core, settings=None):
    # Preserve the existing two-tone palette, with a matching deep-blue option.
    palettes = {
        "#389BFF": ("#83C7FF", "#8BCBFF"),
        "#2979FF": ("#78ADFF", "#8CB9FF"),
    }
    outer, flash = palettes.get(core, (None, None))
    custom = _hex_color((settings or {}).get("easy_outer_color"))
    return (custom or outer or _lighten(core, 0.38),
            flash or _lighten(core, 0.44))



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
    def __init__(self, parent, ease, custom_image=None, settings=None, finished=None,
                 fit_preview=False):
        super().__init__(parent)
        self.ease = ease
        self.finished = finished
        self.fit_preview = fit_preview
        self.duration, self.size, self.color, self.thickness, self.peak = STYLES[ease]
        self.size = hitmarker_size(ease, settings)
        self.global_scale = hitmarker_scale(settings)
        self.color = hitmarker_color(ease, settings)
        self.outer_color, self.flash_color = easy_palette(self.color, settings) if ease == 4 else (None, None)
        self.pixmap = QPixmap(custom_image) if custom_image else QPixmap()
        if not self.pixmap.isNull():
            # Custom artwork retains the previous single-pulse timing.
            self.duration = {1: 240, 2: 140, 3: 180, 4: 220}[ease]
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setAutoFillBackground(False)
        self.setGeometry(parent.rect())
        self.clock = QElapsedTimer()
        self.timer = QTimer(self)
        self.timer.setTimerType(Qt.TimerType.PreciseTimer)
        self.timer.setInterval(8)  # Target ~120 Hz; actual repaint rate is platform-dependent.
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
            if self.finished is None:
                close_effect()
            else:
                self.timer.stop()
                self.hide()
                self.finished(self)
                self.deleteLater()
            return
        if self.geometry() != parent.rect():
            self.setGeometry(parent.rect())
        self.raise_()
        self.update()

    def preview_fit(self):
        """Fit large effects inside the mock reviewer, without altering saved size."""
        if not self.fit_preview or (self.ease == 1 and self.pixmap.isNull()):
            return 1.0
        if not self.pixmap.isNull():
            half_w = self.size * self.peak / 2
            half_h = half_w * self.pixmap.height() / self.pixmap.width()
        elif self.ease == 4:
            half_w = half_h = (self.size * 0.52 + 5) * 1.52
        else:
            half_w = half_h = (self.size * 0.43 + self.thickness + 2) * self.peak
        return min(1.0, max(1, self.width() - 12) / (2 * half_w * self.global_scale),
                   max(1, self.height() - 12) / (2 * half_h * self.global_scale))

    def paintEvent(self, event):
        if not self.clock.isValid():
            return
        t = min(1.0, self.clock.elapsed() / self.duration)
        painter = QPainter(self)
        try:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
            fit = self.preview_fit()
            if fit < 1.0:
                cx, cy = self.width() / 2, self.height() / 2
                painter.translate(cx, cy)
                painter.scale(fit, fit)
                painter.translate(-cx, -cy)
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
        # Immediate damage flash, brief hold, then a smooth fade.
        elapsed = t * self.duration
        fade = max(0.0, (self.duration - elapsed) / (self.duration - 48.0))
        painter.setOpacity(0.82 * min(1.0, fade) ** 1.25)
        edges = (
            (QRectF(0, 0, w, depth), (0, 0, 0, depth)),
            (QRectF(0, h - depth, w, depth), (0, h, 0, h - depth)),
            (QRectF(0, 0, depth, h), (0, 0, depth, 0)),
            (QRectF(w - depth, 0, depth, h), (w, 0, w - depth, 0)),
        )
        edge_color = QColor(self.color)
        inner_color = QColor("#C11928") if self.color == "#EF3542" else edge_color.darker(125)
        edge_color.setAlpha(205)
        inner_color.setAlpha(100)
        transparent_color = QColor(inner_color)
        transparent_color.setAlpha(0)
        for rect, coords in edges:
            gradient = QLinearGradient(*coords)
            gradient.setColorAt(0.0, edge_color)
            gradient.setColorAt(0.35, inner_color)
            gradient.setColorAt(1.0, transparent_color)
            painter.fillRect(rect, QBrush(gradient))

    def paint_critical(self, painter, t):
        # Heavy critical hit with a luminous impact, sharp inner recoil,
        # and rapidly ejecting outer segments that decelerate as they fade.
        elapsed = t * self.duration
        # Keep the initial recoil and flash at their original real-time speed.
        core_scale = _interpolate(elapsed, ((0.0, 1.16), (39.0, 0.92),
                                            (87.0, 1.0), (215.0, 1.0),
                                            (450.0, 0.98)))
        outer_scale = _interpolate(elapsed, ((0.0, 0.99), (42.0, 1.24),
                                             (114.0, 1.43), (300.0, 1.52)))
        core_alpha = _interpolate(elapsed, ((0.0, 1.0), (215.0, 1.0),
                                            (450.0, 0.0)))
        outer_alpha = _interpolate(elapsed, ((0.0, 1.0), (42.0, 1.0),
                                             (114.0, 0.68), (300.0, 0.0)))
        # The outer burst is gone before the central confirmation fades.
        flash = _interpolate(elapsed, ((0.0, 1.0), (39.0, 0.0)))
        normal = QColor(self.color)
        bright = QColor(self.flash_color)
        core_color = QColor(
            round(normal.red() + (bright.red() - normal.red()) * flash),
            round(normal.green() + (bright.green() - normal.green()) * flash),
            round(normal.blue() + (bright.blue() - normal.blue()) * flash),
        )
        painter.translate(self.width() / 2.0, self.height() / 2.0)
        painter.scale(self.global_scale, self.global_scale)
        self.paint_diagonals(painter, 0.40, 0.52, outer_scale,
                             outer_alpha, self.outer_color, 5.0)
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
        if self.pixmap.isNull() and self.ease in (2, 3):
            elapsed = t * self.duration
            settle, hold = (32.0, 105.0) if self.ease == 2 else (41.0, 160.0)
            pulse = 1.0 + (self.peak - 1.0) * max(0.0, 1.0 - elapsed / settle)
            fade = min(1.0, max(0.0, (self.duration - elapsed) / (self.duration - hold)))
        else:
            # Preserve the legacy single-pulse curve for custom PNGs.
            pulse = 1.0 + (self.peak - 1.0) * max(0.0, 1.0 - t / 0.23)
            fade = 1.0 if t <= 0.38 else max(0.0, (1.0 - t) / 0.62)
        painter.setOpacity(fade)
        painter.translate(self.width() / 2.0, self.height() / 2.0)
        painter.scale(pulse * self.global_scale, pulse * self.global_scale)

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
