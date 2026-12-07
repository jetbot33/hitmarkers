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

"""Native, independent upper-left medal renderer."""

from math import cos, sin, pi

from aqt.qt import (
    QBrush, QColor, QElapsedTimer, QFont, QFontMetricsF, QLinearGradient,
    QPainter, QPainterPath, QPainterPathStroker, QPen, QPointF,
    QRadialGradient, QRectF, Qt, QTimer, QWidget,
)

from .achievements import _path, _stroke
from .streaks import MEDALS
from .special_art import LABELS, PALETTES, paint_special
from .legend_schedule import static_legend, ACTIVE_MS
from .legend_motion import ribbon

HUD_WIDTH, HUD_HEIGHT = 170, 160
ROW_STRIDE = 152
RETENTION_MEDALS = frozenset(('timeless', 'monumental', 'mythic', 'eternal', 'deity'))

def medal_category(kind):
    return 0 if isinstance(kind, int) else 2 if kind in RETENTION_MEDALS else 1

def reward_duration(kind):
    return MEDALS[kind][4] if isinstance(kind, int) else 5200 if kind == 'deity' else 4000 if medal_category(kind) == 2 else 3400

def row_width(count):
    return HUD_WIDTH + ROW_STRIDE * max(0, count - 1)

def ordered_rewards(kinds):
    return sorted({medal_category(k): k for k in kinds if k in MEDALS or k in LABELS}.values(), key=medal_category)

DEFAULT_MEDAL_SIZE = 125
MIN_MEDAL_SIZE, MAX_MEDAL_SIZE = 50, 200


def medal_size_percent(config):
    """Validate independently of the regular hitmarker scale."""
    value = config.get("medal_size_percent", DEFAULT_MEDAL_SIZE)
    if type(value) in (int, float) and MIN_MEDAL_SIZE <= value <= MAX_MEDAL_SIZE:
        return value
    return DEFAULT_MEDAL_SIZE


def fit_medal_scale(percent, width, height, award_left=None, count=1):
    """Fit the complete animated bounding box, leaving room for awards."""
    available_width = width - 16
    if award_left is not None:
        available_width = min(available_width, award_left - 15)
    return min(percent / 100, available_width / row_width(count),
               (height - 16) / HUD_HEIGHT)


def curve(t, frames):
    for (a, x), (b, y) in zip(frames, frames[1:]):
        if t <= b:
            u = max(0.0, min(1.0, (t - a) / (b - a)))
            u = u * u * (3 - 2 * u)
            return x + (y - x) * u
    return frames[-1][1]


def _metal(light, dark):
    gradient = QLinearGradient(-30, -40, 30, 40)
    for pos, color in ((0, "#FFFFFF"), (.25, light), (.46, dark),
                       (.65, light), (1, dark)):
        gradient.setColorAt(pos, QColor(color))
    return QBrush(gradient)


def _circle(radius):
    path = QPainterPath()
    path.addEllipse(QPointF(0, 0), radius, radius)
    return path


def _font(size):
    font = QFont()
    font.setPixelSize(size)
    font.setBold(True)
    return font


def _medal_face(p, n, t, intro, shine_length, light, dark):
    metal = _metal(light, dark)
    if 7 <= n < 10:
        for side in (-1, 1):
            for j in range(3):
                points = [(27, -22+j*13), (43-j*2, -30+j*13),
                          (37-j*2, -13+j*13), (27, -10+j*13)]
                wing = _path([(side*x, y) for x, y in points])
                p.fillPath(wing, metal)
                _stroke(p, wing, QBrush(QColor(dark)), .8)
    if n == 10:
        points = []
        for i in range(32):
            a = i*pi/16 - pi/2
            radius = 47 if i % 4 == 0 else 39 if i % 2 == 0 else 34
            points.append((radius*cos(a), radius*sin(a)))
        star = _path(points)
        p.fillPath(star, metal)
        _stroke(p, star, QBrush(QColor("#6B4C21")), 1.5)
        p.fillPath(_circle(38), QColor("#2C2519"))
        _stroke(p, _circle(38), QBrush(QColor("#D3AA61")), 1.4)
        _stroke(p, _circle(35.6), metal, 2.2)

    p.fillPath(_circle(33), QColor("#101218"))
    _stroke(p, _circle(33), QBrush(QColor(dark)), 3.2)
    core = QRadialGradient(QPointF(-9, -12), 48)
    core.setColorAt(0, QColor("#493E28" if n == 10 else "#3B4049"))
    core.setColorAt(1, QColor("#11151B"))
    p.fillPath(_circle(32), QBrush(core))
    _stroke(p, _circle(32), metal, 3.8 if n >= 9 else 2.8)
    _stroke(p, _circle(26.5), QBrush(QColor(light)), .7)
    if n >= 5:
        _stroke(p, _circle(29.5), QBrush(QColor(dark)), .65)
    for j in range(n):
        p.save()
        p.rotate(j * 360 / n)
        p.fillRect(QRectF(-1.4, -31, 2.8, 4), QColor(light))
        p.restore()

    font = _font(28 if n == 10 else 31)
    label = f"{n}x"
    metrics = QFontMetricsF(font)
    text = QPainterPath()
    text.addText(-metrics.horizontalAdvance(label)/2, 10, font, label)
    p.fillPath(text, metal)
    _stroke(p, text, QBrush(QColor(light)), .25)

    if intro <= t <= intro + shine_length:
        u = (t - intro) / shine_length
        # Shine only on the metal rim and multiplier, never the caption.
        stroker = QPainterPathStroker()
        stroker.setWidth(6)
        mask = stroker.createStroke(_circle(31)).united(text)
        p.save()
        p.setClipPath(mask)
        p.setOpacity(p.opacity() * curve(u, ((0, 0), (.5, .85), (1, 0))))
        x = -65 + 130*u
        sheen = QLinearGradient(x-12, -40, x+12, 40)
        sheen.setColorAt(0, QColor(255, 249, 223, 0))
        sheen.setColorAt(.5, QColor(255, 249, 223, 204))
        sheen.setColorAt(1, QColor(255, 249, 223, 0))
        p.fillRect(QRectF(-65, -65, 130, 130), QBrush(sheen))
        p.restore()


class MedalEffect(QWidget):
    """One transient medal; the owner replaces it instead of queueing it.

    award() returns the owner's active promotion widget, if any. Its actual
    occupied geometry takes precedence, even when the window is resized.
    """

    def __init__(self, parent, n, finished, award, size_percent=DEFAULT_MEDAL_SIZE):
        super().__init__(parent)
        self.n = n
        self.finished = finished
        self.award = award
        self.entries = [(k, 0) for k in ordered_rewards((n,) if isinstance(n, (int, str)) else n)]
        self.duration = 0
        self._reset_duration()
        self.size_percent = medal_size_percent({"medal_size_percent": size_percent})
        self.hud_scale = 1.0
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setAutoFillBackground(False)
        self.clock = QElapsedTimer()
        self.timer = QTimer(self)
        self.timer.setTimerType(Qt.TimerType.PreciseTimer)
        self.timer.setInterval(ACTIVE_MS)
        self._legend_hold_signature = None
        self.timer.timeout.connect(self.tick)

    def _reset_duration(self):
        self.duration = max((start + reward_duration(k) for k, start in self.entries), default=0)

    def add_rewards(self, kinds):
        now = self.clock.elapsed()
        active = {medal_category(k): (k, start) for k, start in self.entries
                  if now < start + reward_duration(k)}
        for index, k in enumerate(ordered_rewards(kinds)):
            active[medal_category(k)] = (k, now + 100 * index)
        self.entries = [active[c] for c in sorted(active)]
        self._reset_duration()
        self.tick()

    def drop_streak(self):
        # Keep the other slots in place until a new reward arrives.
        now = self.clock.elapsed()
        self.entries = [(k, min(start, now-reward_duration(k)) if medal_category(k)==0 else start)
                        for k,start in self.entries]
        self._reset_duration()
        self.tick()

    def position(self):
        parent = self.parentWidget()
        if parent is None:
            return False
        award = self.award()
        award_visible = award is not None and award.isVisible()
        scale = fit_medal_scale(self.size_percent, parent.width(), parent.height(),
                                award.geometry().left() if award_visible else None, len(self.entries))
        self.hud_scale = scale
        # If even the minimum readable size will not fit, prioritize the award.
        if scale < MIN_MEDAL_SIZE / 100:
            return False
        w, h = round(row_width(len(self.entries))*scale), round(HUD_HEIGHT*scale)
        self.setGeometry(8, min(48, max(0, parent.height()-h-8)), w, h)
        if award_visible:
            if self.geometry().adjusted(-6, -6, 6, 6).intersects(award.geometry()):
                return False
        return True

    def start(self):
        self.clock.start()
        self.entries = [(k, 100*i) for i,(k,_) in enumerate(self.entries)]
        self._reset_duration()
        self.tick()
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
        now = self.clock.elapsed()
        hold = static_legend(self.entries, now, reward_duration)
        # Keep a low-frequency geometry/award poll during LEGEND's static hold.
        # A simultaneous active or future reward restores the original cadence.
        interval = hold[2] if hold else ACTIVE_MS
        if self.timer.interval() != interval:
            self.timer.setInterval(interval)
        visible = self.position()
        previously_visible = self.isVisible()
        self.setVisible(visible)
        if visible:
            self.raise_()
            signature = (hold[:2], tuple(self.entries), self.geometry().getRect(), self.hud_scale) if hold else None
            if signature is None or not previously_visible or signature != self._legend_hold_signature:
                self.update()
            self._legend_hold_signature = signature
        else:
            self._legend_hold_signature = None

    def paintEvent(self, event):
        if not self.clock.isValid():
            return
        now = self.clock.elapsed()
        p = QPainter(self)
        try:
            p.setRenderHint(QPainter.RenderHint.Antialiasing)
            p.setRenderHint(QPainter.RenderHint.TextAntialiasing)
            p.scale(self.hud_scale, self.hud_scale)
            for index, (kind, start) in enumerate(self.entries):
                t = now - start
                if not 0 <= t < reward_duration(kind):
                    continue
                p.save()
                try:
                    p.translate(index * ROW_STRIDE, 0)
                    self.paint_reward(p, kind, t)
                finally:
                    p.restore()
        finally:
            p.end()

    def paint_reward(self, p, kind, t):
        if isinstance(kind, int):
            name, light, dark, size, duration, intro, shine, fade = MEDALS[kind]
            punch = curve(t, ((0, .79), (intro*.35, 1.14 if kind == 10 else 1.10),
                              (intro*.73, .97), (intro, 1), (duration-fade, 1),
                              (duration, .97)))
        else:
            name = LABELS[kind][0]
            light, dark, _ = PALETTES[kind]
            duration = reward_duration(kind)
            intro, fade = (420, 500) if kind == "deity" else (220, 400)
            if kind == "monumental":
                # Worldbreaker owns its own assembly/recoil; avoid double punch.
                fade = 500
                punch = 1.0
            else:
                punch = curve(t, ((0, .80), (intro*.35, 1.12), (intro*.73, .97),
                                  (intro, 1), (duration-fade, 1), (duration, .97)))
        alpha = curve(t, ((0, 0), (65, 1), (duration-fade, 1), (duration, 0)))
        p.translate(HUD_WIDTH/2, HUD_HEIGHT/2)
        p.scale(punch, punch)
        p.translate(-HUD_WIDTH/2, -HUD_HEIGHT/2)
        p.setOpacity(alpha)
        p.save()
        try:
            p.translate(85, 65)
            if isinstance(kind, int):
                p.scale(size/64, size/64)
                _medal_face(p, kind, t, intro, shine, light, dark)
            else:
                # Same compact face envelope as the existing streak medals.
                p.scale(.82, .82)
                paint_special(p, kind, t, alpha)
        finally:
            p.restore()
        if kind == "monumental":
            title_alpha, title_scale, title_y = ribbon(t)
            p.setOpacity(alpha * title_alpha)
            p.translate(85, 113 + title_y)
            p.scale(title_scale, title_scale)
            p.translate(-85, -113)
        font = _font(12)
        metrics = QFontMetricsF(font)
        width = max(84, min(132, metrics.horizontalAdvance(name)+22))
        while metrics.horizontalAdvance(name) > width-14 and font.pixelSize() > 9:
            font.setPixelSize(font.pixelSize()-1)
            metrics = QFontMetricsF(font)
        x, y = 85, 126 if kind == 10 else 113
        half = width/2
        ribbon = _path([(x-half+6,y-9),(x+half-6,y-9),(x+half,y),
                        (x+half-6,y+9),(x-half+6,y+9),(x-half,y)])
        p.fillPath(ribbon, QColor("#1B1E24"))
        _stroke(p, ribbon, QBrush(QColor(light)), 1)
        p.setFont(font)
        p.setPen(QColor(light))
        p.drawText(QPointF(x-metrics.horizontalAdvance(name)/2,
                           y+(metrics.ascent()-metrics.descent())/2), name)
