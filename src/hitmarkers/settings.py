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

"""Native settings dialog and isolated, real-renderer previews for Hitmarkers."""

import json
from collections import deque
from pathlib import Path

from aqt import mw
from aqt.qt import (
    QCheckBox, QColor, QColorDialog, QComboBox, QDialog, QDialogButtonBox,
    QFrame, QGridLayout, QGroupBox, QHBoxLayout, QLabel, QPixmap, QPushButton,
    QSizePolicy, QSlider, QSpinBox, QTabWidget, QTimer, Qt, QVBoxLayout, QWidget,
)

from .achievements import AchievementEffect, DURATIONS, MAX_PENDING
from .effects import (
    ReviewEffect, _COLOR_KEYS, _COLOR_PRESETS, _hex_color, easy_palette,
    hitmarker_color, hitmarker_size,
)
from .reviewer import _DEFAULT_DURATION, _RATING_IMAGES, _find_media


DEFAULTS = json.loads(Path(__file__).with_name("config.json").read_text(encoding="utf-8"))
NAMES = {1: "Again", 2: "Hard", 3: "Good", 4: "Easy"}
SIZE_KEYS = {2: "hard_size", 3: "good_size", 4: "easy_size"}


def _color_value(ease, value):
    if isinstance(value, str):
        preset = value.strip().lower().replace(" ", "_").replace("-", "_")
        if preset in _COLOR_PRESETS[ease]:
            return preset
        custom = _hex_color(value.strip())
        if custom:
            return custom
    return DEFAULTS[_COLOR_KEYS[ease]]


def normalized_settings(config):
    """Display the same effective defaults as the renderer, without writing them."""
    settings = dict(DEFAULTS)
    for key in ("animated_hitmarkers", "play_hitmarker_sounds",
                "show_promoted", "show_prestige"):
        settings[key] = bool(config.get(key, DEFAULTS[key]))
    # Preserve valid fractional scales until the user moves the integer slider.
    raw_scale = config.get("size_percent", DEFAULTS["size_percent"])
    settings["size_percent"] = (raw_scale if type(raw_scale) in (int, float)
                                and 25 <= raw_scale <= 250 else DEFAULTS["size_percent"])
    for ease, key in SIZE_KEYS.items():
        settings[key] = hitmarker_size(ease, config)
    for ease, key in _COLOR_KEYS.items():
        settings[key] = _color_value(ease, config.get(key))
    settings["easy_outer_color"] = _hex_color(config.get("easy_outer_color")) or "auto"
    return settings


def _note(text):
    label = QLabel(text)
    label.setWordWrap(True)
    return label


class ColorControl(QWidget):
    """A named preset plus a custom RGB swatch, with no global state."""

    def __init__(self, choices, changed, parent=None):
        super().__init__(parent)
        self.choices = choices
        self.changed = changed
        self.value = next(iter(choices))
        self.effective = "#FFFFFF"
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(5)
        self.combo = QComboBox()
        for key, name in choices.items():
            self.combo.addItem(name, key)
        self.combo.addItem("Custom color", "custom")
        self.swatch = QPushButton()
        self.swatch.setFixedWidth(36)
        self.swatch.setAccessibleName("Choose custom color")
        layout.addWidget(self.combo, 1)
        layout.addWidget(self.swatch)
        self.combo.currentIndexChanged.connect(self._select)
        self.swatch.clicked.connect(self._pick)

    def sync(self, value, effective):
        self.value = value
        self.effective = QColor(effective).name().upper()
        self.combo.blockSignals(True)
        index = self.combo.findData(value if value in self.choices else "custom")
        self.combo.setCurrentIndex(index)
        self.combo.blockSignals(False)
        self.swatch.setStyleSheet(
            "QPushButton { background-color: " + self.effective +
            "; border: 1px solid #808080; border-radius: 4px; min-height: 20px; }"
        )
        self.swatch.setToolTip(self.effective + " — choose custom color")

    def _select(self, _index):
        key = self.combo.currentData()
        self.changed(self.effective if key == "custom" else key)

    def _pick(self):
        color = QColorDialog.getColor(QColor(self.effective), self, "Custom hitmarker color")
        if color.isValid():
            self.changed(color.name().upper())


class PreviewStage(QFrame):
    """A mock reviewer, with its own real Qt renderers and private queue."""

    def __init__(self, settings, parent=None):
        super().__init__(parent)
        self.settings = settings
        self.hit = None
        self.award = None
        self.pending = deque(maxlen=MAX_PENDING)
        self.static_label = None
        self.static_timer = QTimer(self)
        self.static_timer.setSingleShot(True)
        self.static_timer.timeout.connect(self.clear_hit)
        self.setObjectName("hitmarkersPreview")
        self.setMinimumSize(420, 340)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        bar = QLabel("Decks       Add       Browse       Stats")
        bar.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(bar)
        layout.addStretch(1)
        word = QLabel("達成")
        word.setAlignment(Qt.AlignmentFlag.AlignCenter)
        font = word.font()
        font.setPointSize(30)
        word.setFont(font)
        layout.addWidget(word)
        meaning = QLabel("Achievement; accomplishment")
        meaning.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(meaning)
        layout.addStretch(1)
        self.status = QLabel(" ")
        self.status.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        answers = QHBoxLayout()
        self.buttons = {}
        for ease, name in NAMES.items():
            button = QPushButton(name)
            button.setAutoDefault(False)
            button.clicked.connect(lambda _checked=False, n=ease: self.play_hit(n))
            answers.addWidget(button)
            self.buttons[ease] = button
        layout.addLayout(answers)
        self.dark = True
        self.set_dark(True)

    def set_dark(self, dark):
        self.dark = dark
        bg, ink, border, button = (
            ("#191B20", "#E7E9ED", "#454953", "#2D3038") if dark else
            ("#FAFAFC", "#272931", "#C5C9D0", "#ECEEF2")
        )
        self.setStyleSheet(
            "QFrame#hitmarkersPreview { background: " + bg + "; border: 1px solid " +
            border + "; border-radius: 8px; }"
            "QFrame#hitmarkersPreview QLabel { color: " + ink + "; background: transparent; }"
            "QFrame#hitmarkersPreview QPushButton { color: " + ink + "; background: " +
            button + "; border: 1px solid " + border + "; border-radius: 5px; padding: 7px 3px; }"
            "QFrame#hitmarkersPreview QPushButton:pressed { border-color: #808080; }"
        )
        self.update_colors()

    def update_colors(self):
        for ease, button in self.buttons.items():
            button.setStyleSheet("QPushButton { border-bottom: 2px solid " +
                                 hitmarker_color(ease, self.settings()) + "; }")

    def clear_hit(self):
        self.static_timer.stop()
        if self.hit is not None:
            effect, self.hit = self.hit, None
            effect.timer.stop()
            effect.hide()
            effect.deleteLater()
        if self.static_label is not None:
            label, self.static_label = self.static_label, None
            label.hide()
            label.deleteLater()

    def _hit_finished(self, effect):
        if self.hit is effect:
            self.hit = None

    def play_hit(self, ease):
        self.clear_hit()
        self.status.setText(" ")
        settings = dict(self.settings())
        custom = _find_media("images", _RATING_IMAGES[ease])
        if settings["animated_hitmarkers"]:
            self.hit = ReviewEffect(self, ease, custom, settings,
                                    finished=self._hit_finished, fit_preview=True)
            self.hit.start()
            self._update_fit_status()
        else:
            # Match feedback.confirm's static image selection, width and hold.
            result = "lapsed" if ease == 1 else "passed"
            image = custom or _find_media("images", result + ".png")
            if not image:
                self.status.setText("No static artwork found for this rating.")
                return
            pixmap = QPixmap(image)
            if pixmap.isNull():
                self.status.setText("Static artwork could not be loaded.")
                return
            label = QLabel(self)
            label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
            label.setPixmap(pixmap.scaledToWidth(64, Qt.TransformationMode.SmoothTransformation))
            label.adjustSize()
            self.static_label = label
            self._position_static()
            label.show()
            label.raise_()
            self.static_timer.start(_DEFAULT_DURATION)

    def _position_static(self):
        if self.static_label is not None:
            label = self.static_label
            label.move((self.width() - label.width()) // 2,
                       (self.height() - label.height()) // 2)

    def _update_fit_status(self):
        if self.hit is not None:
            fit = self.hit.preview_fit()
            self.status.setText(f"Preview scaled to {fit:.0%}; review size unchanged."
                                if fit < 1 else " ")

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._position_static()
        if self.hit is not None:
            self.hit.setGeometry(self.rect())
            self._update_fit_status()

    def play_award(self, kind):
        if kind not in DURATIONS:
            return
        if self.award is not None:
            self.pending.append(kind)
            return
        self.award = AchievementEffect(self, kind, self._award_finished)
        self.award.start()

    def _award_finished(self, effect):
        if self.award is not effect:
            return
        self.award = None
        if self.pending:
            self.play_award(self.pending.popleft())

    def clear(self):
        self.clear_hit()
        self.pending.clear()
        if self.award is not None:
            effect, self.award = self.award, None
            effect.stop()


class SettingsDialog(QDialog):
    def __init__(self, parent):
        super().__init__(parent)
        self.setWindowTitle("Hitmarkers Settings")
        self.setMinimumSize(840, 540)
        self.resize(960, 620)
        self.original_config = dict(parent.addonManager.getConfig(__name__) or {})
        self.initial = normalized_settings(self.original_config)
        self.restored_defaults = False
        self.values = dict(self.initial)
        self.checks = {}
        self.sizes = {}
        self.colors = {}
        self.replay_ease = 3
        self.replay = QTimer(self)
        self.replay.setSingleShot(True)
        self.replay.setInterval(140)
        self.replay.timeout.connect(lambda: self.stage.play_hit(self.replay_ease))

        outer = QVBoxLayout(self)
        heading = QLabel("Hitmarkers Settings")
        font = heading.font()
        font.setPointSize(font.pointSize() + 4)
        font.setBold(True)
        heading.setFont(font)
        outer.addWidget(heading)
        outer.addWidget(_note("Review feedback and progression"))
        content = QHBoxLayout()
        outer.addLayout(content, 1)
        self.tabs = QTabWidget()
        self.tabs.setMinimumWidth(340)
        self.tabs.addTab(self._general_tab(), "General")
        self.tabs.addTab(self._appearance_tab(), "Appearance")
        self.tabs.addTab(self._awards_tab(), "Awards")
        self.tabs.setCurrentIndex(1)
        content.addWidget(self.tabs, 0)

        right = QVBoxLayout()
        content.addLayout(right, 1)
        preview_header = QHBoxLayout()
        preview_header.addWidget(QLabel("Live preview"))
        preview_header.addStretch()
        self.theme_button = QPushButton("Light mode")
        self.theme_button.setAutoDefault(False)
        self.theme_button.clicked.connect(self._toggle_theme)
        preview_header.addWidget(self.theme_button)
        right.addLayout(preview_header)
        self.stage = PreviewStage(lambda: self.values)
        right.addWidget(self.stage, 1)
        for button in self.stage.buttons.values():
            button.clicked.connect(lambda _checked=False: self.replay.stop())
        right.addWidget(QLabel("Preview achievements"))
        awards = QHBoxLayout()
        for kind, text in (("promoted", "Promoted"), ("prestige", "Prestige")):
            button = QPushButton(text)
            button.setAutoDefault(False)
            button.clicked.connect(lambda _checked=False, k=kind: self.stage.play_award(k))
            awards.addWidget(button)
        right.addLayout(awards)
        right.addWidget(_note("Previews use the actual graphics and your unsaved settings. "
                              "They are silent and never change cards or statistics. "
                              "Awards can be previewed even when disabled for reviews."))
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel |
            QDialogButtonBox.StandardButton.RestoreDefaults
        )
        buttons.accepted.connect(self._save)
        buttons.rejected.connect(self.reject)
        buttons.button(QDialogButtonBox.StandardButton.RestoreDefaults).clicked.connect(
            self._restore_defaults)
        outer.addWidget(buttons)
        self._sync()

    def _checkbox(self, key, title, description, layout):
        box = QCheckBox(title)
        box.toggled.connect(lambda value, k=key: self._change(
            k, value, 3 if k == "animated_hitmarkers" else None))
        self.checks[key] = box
        layout.addWidget(box)
        layout.addWidget(_note(description))

    def _general_tab(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        self._checkbox("animated_hitmarkers", "Animated effects",
                       "Use animated effects instead of the original static images.", layout)
        self._checkbox("play_hitmarker_sounds", "Hitmarker sounds",
                       "Original add-on sounds may interrupt card audio or other answer sounds.", layout)
        layout.addSpacing(12)
        layout.addWidget(_note("Animation timing: 8 ms precise timer (approximately 120 Hz target). "
                               "Actual rendering cadence depends on your display and system."))
        layout.addStretch()
        return page

    def _appearance_tab(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        global_box = QGroupBox("Global size")
        global_layout = QVBoxLayout(global_box)
        line = QHBoxLayout()
        line.addWidget(QLabel("Scale"))
        line.addStretch()
        self.scale_label = QLabel("120%")
        line.addWidget(self.scale_label)
        global_layout.addLayout(line)
        self.scale = QSlider(Qt.Orientation.Horizontal)
        self.scale.setRange(25, 250)
        self.scale.setAccessibleName("Global hitmarker size")
        self.scale.valueChanged.connect(lambda value: self._change("size_percent", value, 3))
        global_layout.addWidget(self.scale)
        layout.addWidget(global_box)

        group = QGroupBox("Individual effects")
        grid = QGridLayout(group)
        grid.addWidget(QLabel("Effect"), 0, 0)
        grid.addWidget(QLabel("Size"), 0, 1)
        grid.addWidget(QLabel("Color"), 0, 2)
        for ease, name in NAMES.items():
            grid.addWidget(QLabel(name), ease, 0)
            if ease in SIZE_KEYS:
                spin = QSpinBox()
                spin.setRange(16, 256)
                spin.setSuffix(" px")
                spin.setAccessibleName(name + " base size")
                spin.valueChanged.connect(lambda value, n=ease: self._change(
                    SIZE_KEYS[n], value, n))
                self.sizes[ease] = spin
                grid.addWidget(spin, ease, 1)
            else:
                grid.addWidget(QLabel("Edges"), ease, 1)
            choices = {key: key.replace("_", " ").capitalize()
                       for key in _COLOR_PRESETS[ease]}
            if ease == 3:
                choices["white"] = "Classic white"
            control = ColorControl(choices, lambda value, n=ease: self._change(
                _COLOR_KEYS[n], value, n))
            control.combo.setAccessibleName(name + " color preset")
            control.swatch.setAccessibleName(name + " custom color")
            self.colors[ease] = control
            grid.addWidget(control, ease, 2)
        grid.addWidget(QLabel("Easy outer"), 5, 0, 1, 2)
        self.outer_color = ColorControl({"auto": "Automatic"},
                                        lambda value: self._change("easy_outer_color", value, 4))
        self.outer_color.combo.setAccessibleName("Easy outer color preset")
        self.outer_color.swatch.setAccessibleName("Easy outer custom color")
        grid.addWidget(self.outer_color, 5, 2)
        grid.setColumnStretch(2, 1)
        layout.addWidget(group)
        layout.addWidget(_note("Global scaling preserves proportions. Again follows window edges. "
                               "Custom PNGs keep their original colors; static images stay 64 px."))
        layout.addStretch()
        return page

    def _awards_tab(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        self._checkbox("show_promoted", "Promoted — CARD LEARNED",
                       "A new or learning card enters review. Duration: 1,200 ms.", layout)
        layout.addSpacing(14)
        self._checkbox("show_prestige", "Prestige — CARD MASTERED",
                       "A review interval crosses the 21-day maturity threshold. "
                       "Duration: 1,600 ms.", layout)
        layout.addSpacing(14)
        layout.addWidget(_note("Awards appear in the top-right, independently of regular hitmarkers."))
        layout.addStretch()
        return page

    def _change(self, key, value, ease=None):
        self.values[key] = value
        self._sync()
        if ease is not None:
            self.replay_ease = ease
            self.replay.start()

    def _sync(self):
        for key, box in self.checks.items():
            box.blockSignals(True)
            box.setChecked(self.values[key])
            box.blockSignals(False)
        self.scale.blockSignals(True)
        self.scale.setValue(round(self.values["size_percent"]))
        self.scale.blockSignals(False)
        self.scale_label.setText(f'{self.values["size_percent"]:g}%')
        for ease, spin in self.sizes.items():
            spin.blockSignals(True)
            spin.setValue(self.values[SIZE_KEYS[ease]])
            spin.blockSignals(False)
        for ease, control in self.colors.items():
            control.sync(self.values[_COLOR_KEYS[ease]], hitmarker_color(ease, self.values))
        outer, _flash = easy_palette(hitmarker_color(4, self.values), self.values)
        self.outer_color.sync(self.values["easy_outer_color"], outer)
        self.stage.update_colors()

    def _toggle_theme(self):
        self.stage.set_dark(not self.stage.dark)
        self.theme_button.setText("Light mode" if self.stage.dark else "Dark mode")

    def _restore_defaults(self):
        self.values = dict(DEFAULTS)
        self.restored_defaults = True
        self._sync()
        self.replay_ease = 3
        self.replay.start()

    def _save(self):
        # Preserve unknown keys and any untouched settings. No writes on cancel.
        config = dict(self.parent().addonManager.getConfig(__name__) or {})
        for key, value in self.values.items():
            if self.restored_defaults or value != self.initial[key]:
                config[key] = value
        self.parent().addonManager.writeConfig(__name__, config)
        self.accept()

    def done(self, result):
        self.replay.stop()
        self.stage.clear()
        super().done(result)


def open_settings():
    if mw is None:
        return
    dialog = SettingsDialog(mw)
    try:
        dialog.exec()
    finally:
        dialog.replay.stop()
        dialog.stage.clear()
        dialog.deleteLater()
