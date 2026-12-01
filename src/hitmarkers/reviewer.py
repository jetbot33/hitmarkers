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

# Fork modification: optional media; animated effects do not require PNG/WAV files.
import sys
from typing import Optional

from anki.cards import Card
from anki.consts import (
    CARD_TYPE_NEW, CARD_TYPE_LRN, CARD_TYPE_REV, CARD_TYPE_RELEARNING,
    QUEUE_TYPE_PREVIEW,
)
from aqt import mw
from aqt.gui_hooks import (
    reviewer_did_answer_card, reviewer_will_answer_card, state_will_change,
)
from aqt.reviewer import Reviewer
from aqt.qt import QTimer

from .consts import PACKAGE_PATH, USER_FILES_PATH
from .feedback import confirm, close_confirm
from .achievements import show_achievement, clear_achievements
from .graduation_sync import GraduationTiming, SOUND_PACKAGE, graduation_wait

_DEFAULT_MEDIA_SET = "hitmarkers"
_DEFAULT_DURATION = 200
_RATING_IMAGES = {1: "again.png", 2: "hard.png", 3: "good.png", 4: "easy.png"}


def _find_media(media_type: str, filename: str) -> Optional[str]:
    # Each file is optional. Prefer user overrides over bundled files.
    for root in (USER_FILES_PATH, PACKAGE_PATH):
        candidate = root / media_type / _DEFAULT_MEDIA_SET / filename
        if candidate.is_file():
            return str(candidate)
    return None


_before_answer = None


def _show_timed_award(kind, synced):
    if mw is None or mw.state != "review":
        return
    if synced:
        # An audio-paired award must start now, not wait behind an older HUD.
        clear_achievements()
    show_achievement(mw, kind)


_award_timing = GraduationTiming(QTimer.singleShot, _show_timed_award)


def milestone_flags(old_type, old_interval, new_type, new_interval):
    """Detect scheduling transitions, not answer button labels."""
    if new_type != CARD_TYPE_REV:
        return False, False
    learned = old_type in (CARD_TYPE_NEW, CARD_TYPE_LRN, CARD_TYPE_RELEARNING)
    mastered = old_interval < 21 <= new_interval
    return learned, mastered


def before_answer_card(ease_tuple, reviewer: Reviewer, card: Card):
    global _before_answer
    # Store primitives: Anki reloads the same Card object after scheduling.
    _before_answer = (
        card.id, card.type, card.ivl, card.queue,
        getattr(sys.modules.get(SOUND_PACKAGE), "play_grad", None),
    ) if ease_tuple[0] else None
    return ease_tuple


def on_answer_card(reviewer: Reviewer, card: Card, ease: int):
    global _before_answer
    before, _before_answer = _before_answer, None
    if ease not in _RATING_IMAGES:
        return

    custom = _find_media("images", _RATING_IMAGES[ease])
    result = "lapsed" if ease == 1 else "passed"
    image = custom or _find_media("images", result + ".png") or ""
    sound = _find_media("sounds", result + ".wav") or ""

    # Built-in animations render without any media. In static mode, a
    # missing PNG simply skips the visual; a missing WAV skips audio.
    # Empty strings are safe for feedback.confirm's Path(...).is_file().
    confirm(image, sound, _DEFAULT_DURATION, ease, custom)

    if mw is None or before is None or before[0] != card.id:
        return
    if before[3] == QUEUE_TYPE_PREVIEW or card.queue == QUEUE_TYPE_PREVIEW:
        return
    learned, mastered = milestone_flags(before[1], before[2], card.type, card.ivl)
    settings = mw.addonManager.getConfig(__name__) or {}
    # A direct leap into maturity receives the higher achievement only.
    kind = None
    if mastered and settings.get("show_prestige", True):
        kind = "prestige"
    elif learned and settings.get("show_promoted", True):
        kind = "recovered" if before[1] == CARD_TYPE_RELEARNING else "promoted"

    audio = sys.modules.get(SOUND_PACKAGE)
    try:
        config = (mw.addonManager.getConfig(SOUND_PACKAGE) or {}) if audio else {}
    except Exception:
        config = {}
    wait = graduation_wait(audio, config, before[3], card.queue)
    if kind:
        _award_timing.start(kind, audio, before[4], wait)
    elif wait is not None:
        # A newer graduation sound with visuals disabled must not be matched
        # to a previous pending visual.
        _award_timing.cancel()


def on_state_change(new_state, old_state):
    global _before_answer
    if old_state == "review" and new_state != "review":
        _before_answer = None
        _award_timing.cancel()
        close_confirm()
        clear_achievements()


def hook_into_reviewer():
    reviewer_will_answer_card.append(before_answer_card)
    reviewer_did_answer_card.append(on_answer_card)
    state_will_change.append(on_state_change)
