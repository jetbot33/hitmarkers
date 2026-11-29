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

"""
Visual feedback (with optional audio toggle).

Original source: https://github.com/glutanimate/hitmarkers/blob/main/src/hitmarkers/feedback.py
Audio toggle patch: play_hitmarker_sounds in config.json, off by default.
Modified in this fork on 2026-11-28.
"""

from pathlib import Path
from typing import Optional

from aqt import mw
from aqt.qt import QLabel, QPixmap, QPoint, Qt, QTimer
from aqt.sound import av_player

from .effects import close_effect, show_effect

_lab: Optional[QLabel] = None
_timer: Optional[QTimer] = None


def close_confirm():
    global _lab, _timer  # noqa: PLW0603
    close_effect()
    if _lab:
        try:
            _lab.deleteLater()
        except Exception:
            pass
        _lab = None
    if _timer:
        _timer.stop()
        _timer.deleteLater()
        _timer = None


def confirm(image_path: str, audio_path: str, period: int, ease=None, custom_image=None):
    global _timer, _lab  # noqa: PLW0603
    if mw is None:
        return
    parent = mw
    close_confirm()

    settings = mw.addonManager.getConfig(__name__) or {}
    if settings.get("animated_hitmarkers", True) and ease in (1, 2, 3, 4):
        show_effect(parent, ease, custom_image, settings)
    elif Path(image_path).is_file():
        lab = QLabel(parent=parent)
        img = QPixmap(image_path).scaledToWidth(
            64, mode=Qt.TransformationMode.SmoothTransformation
        )
        lab.setPixmap(img)
        lab.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        lab.setAutoFillBackground(False)
        lab.setWindowFlags(
            Qt.WindowType.ToolTip
            | Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.NoDropShadowWindowHint
        )
        center = parent.frameGeometry().center()
        qp = QPoint(int(round(img.width() * 0.5)), int(round(img.height() * 0.5)))
        lab.move(center - qp)

        lab.show()
        _timer = mw.progress.timer(period, close_confirm, False, parent=parent)
        _lab = lab

    # Read saved config for each answer; audio is independent of visual settings.
    if settings.get("play_hitmarker_sounds", False) and Path(audio_path).is_file():
        mw.progress.single_shot(
            1, lambda: av_player.play_file(filename=audio_path), False
        )
