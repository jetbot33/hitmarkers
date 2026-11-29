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
from typing import Optional

from anki.cards import Card
from aqt.gui_hooks import reviewer_did_answer_card
from aqt.reviewer import Reviewer

from .consts import PACKAGE_PATH, USER_FILES_PATH
from .feedback import confirm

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


def on_answer_card(reviewer: Reviewer, card: Card, ease: int):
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


def hook_into_reviewer():
    reviewer_did_answer_card.append(on_answer_card)
