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
    operation_did_execute,
)
from aqt.reviewer import Reviewer
from aqt.qt import QTimer

from .consts import PACKAGE_PATH, USER_FILES_PATH
from .feedback import confirm, close_confirm
from .achievements import show_achievement, clear_achievements
from .graduation_sync import GraduationTiming, SOUND_PACKAGE, graduation_wait
from . import achievements, ranks, special_achievements
from .medals import MedalEffect, medal_size_percent
from .streaks import Answer, Session, MEDALS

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
_session = Session()
_medal = None
_rank_waiting = False
_special_after_rank = None


def _cancel_awards():
    global _rank_waiting, _special_after_rank
    _rank_waiting = False
    _special_after_rank = None
    _award_timing.cancel()


def _clear_medal():
    global _medal
    if _medal is not None:
        effect, _medal = _medal, None
        effect.stop()


def _medal_finished(effect):
    global _medal
    if _medal is effect:
        _medal = None


def _show_medal(n, settings):
    global _medal
    _clear_medal()
    if mw is not None and n in MEDALS:
        _medal = MedalEffect(mw, n, _medal_finished, lambda: achievements._active,
                             size_percent=medal_size_percent(settings))
        _medal.start()


def _last_review_id(cid):
    try:
        return mw.col.db.scalar("select max(id) from revlog where cid = ?", cid) or 0
    except Exception:
        return None


def _reconcile_session():
    # Only read known review rows. Never change the collection or its undo stack.
    ids = [a.review_id for a in _session.journal]
    if not ids or mw is None or mw.col is None:
        return
    try:
        surviving = set()
        for i in range(0, len(ids), 400):
            batch = ids[i:i + 400]
            placeholders = ",".join("?" for _ in batch)
            surviving.update(mw.col.db.list(
                "select id from revlog where id in (" + placeholders + ")", *batch))
    except Exception:
        # A failed read is not evidence of an undo.
        return
    if _session.reconcile(surviving):
        _clear_medal()
        _cancel_awards()
        clear_achievements()


def _on_operation(changes, handler):
    if mw is not None and mw.state == "review" and handler is not mw.reviewer:
        _reconcile_session()


def _show_timed_award(kind, synced):
    global _rank_waiting, _special_after_rank
    special, _special_after_rank = _special_after_rank, None
    _rank_waiting = False
    if mw is None or mw.state != "review":
        return
    if synced:
        # An audio-paired award must start now, not wait behind an older HUD.
        clear_achievements()
    show_achievement(mw, kind)
    if special:
        show_achievement(mw, special)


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
    # Catch undo/redo even if a third-party add-on omits the operation hook.
    if ease_tuple[0]:
        _reconcile_session()
    # Store primitives: Anki reloads the same Card object after scheduling.
    _before_answer = (
        card.id, card.type, card.ivl, card.queue,
        getattr(sys.modules.get(SOUND_PACKAGE), "play_grad", None),
        _last_review_id(card.id),
        ranks.prepare(reviewer, card) if card.queue != QUEUE_TYPE_PREVIEW else {},
        special_achievements.capture(mw.col, card) if mw is not None and mw.col is not None else None,
    ) if ease_tuple[0] else None
    return ease_tuple


def on_answer_card(reviewer: Reviewer, card: Card, ease: int):
    global _before_answer, _rank_waiting, _special_after_rank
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
    settings = mw.addonManager.getConfig(__name__) or {}
    # Only committed, newly logged answers can trigger rewards. The rank
    # decision was attached to Anki's native answer state before scheduling.
    review_id = _last_review_id(card.id)
    committed = before[5] is not None and review_id and review_id > before[5]
    kind = ranks.committed_award(before[6], card, ease) if committed else None
    # Preserve graduation/recovery feedback on older or incompatible
    # custom-data implementations, but never invent advanced promotions.
    if committed and not before[6] and ease > 1 and card.type == CARD_TYPE_REV:
        if before[1] in (CARD_TYPE_NEW, CARD_TYPE_LRN):
            kind = "promoted"
        elif before[1] == CARD_TYPE_RELEARNING:
            kind = "recovered"
    if kind in ("promoted", "recovered") and not settings.get("show_promoted", True):
        kind = None
    elif kind in ("prestige", "master", "immortal") and not settings.get("show_prestige", True):
        kind = None

    special = None
    if committed and ease > 1 and settings.get("show_special_medals", True):
        special = special_achievements.committed_medal(mw.col, before[7], card, ease, review_id)

    if committed:
        medal = _session.record(Answer(card.id, ease, kind or "", review_id))
        if ease == 1 or not settings.get("show_medals", True):
            _clear_medal()
        elif medal is not None:
            _show_medal(medal, settings)
    else:
        # A missing identity cannot safely extend a streak.
        _clear_medal()
        _session.__init__()

    audio = sys.modules.get(SOUND_PACKAGE)
    try:
        config = (mw.addonManager.getConfig(SOUND_PACKAGE) or {}) if audio else {}
    except Exception:
        config = {}
    wait = graduation_wait(audio, config, before[3], card.queue)
    if kind:
        _rank_waiting = True
        if special:
            _special_after_rank = special
        _award_timing.start_reward(kind, audio, before[4], wait, config,
                                   before[3], card.queue)
    elif wait is not None:
        # A newer graduation sound with visuals disabled must not be matched
        # to a previous pending visual.
        special = special or _special_after_rank
        _cancel_awards()
        if special:
            show_achievement(mw, special)
    elif special:
        if _rank_waiting:
            _special_after_rank = special
        else:
            show_achievement(mw, special)


def on_state_change(new_state, old_state):
    global _before_answer
    if old_state == "review" and new_state != "review":
        _before_answer = None
        _cancel_awards()
        _clear_medal()
        _session.__init__()
        close_confirm()
        clear_achievements()


def hook_into_reviewer():
    reviewer_will_answer_card.append(before_answer_card)
    reviewer_did_answer_card.append(on_answer_card)
    state_will_change.append(on_state_change)
    operation_did_execute.append(_on_operation)
