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

"""Pure medal definitions and undoable answer-based session tracking."""

from dataclasses import dataclass

# name, highlight, shadow, face diameter, total, entrance, shine, fade (ms)
MEDALS = {
    2: ("DOUBLE KILL", "#C6CED8", "#63717F", 56, 3500, 150, 250, 300),
    3: ("TRIPLE KILL", "#C6CED8", "#63717F", 56, 3500, 150, 250, 300),
    4: ("QUAD KILL", "#E2E7EE", "#788491", 56, 3500, 150, 250, 300),
    5: ("BLOODTHIRSTY", "#83C7FF", "#285B92", 60, 4000, 180, 270, 350),
    6: ("RAMPAGE", "#83C7FF", "#285B92", 60, 4000, 180, 270, 350),
    7: ("MERCILESS", "#B9A6FF", "#624C9E", 64, 4500, 180, 320, 350),
    8: ("MONSTER", "#C9B4FF", "#6850A4", 64, 4500, 180, 320, 350),
    9: ("UNSTOPPABLE", "#F2AF63", "#985222", 64, 4500, 180, 320, 350),
    10: ("GODLIKE", "#F5D58F", "#93702F", 72, 5500, 220, 400, 400),
}


@dataclass(frozen=True)
class Answer:
    card_id: int
    ease: int
    award: str = ""
    # The unique review-log identity is captured after Anki commits an answer.
    review_id: int = 0


class Session:
    """No Anki writes. Store answer events; only confirmed undo removes an event."""

    def __init__(self):
        self.events = []
        self.journal = []
        self.streak = 0
        self.longest = 0
        self.ratings = [0, 0, 0, 0]
        self.medals = {n: 0 for n in MEDALS}
        self.awards = {k: 0 for k in ("promoted", "recovered", "prestige", "master", "immortal")}
        self.cards = {}

    def record(self, answer):
        if (answer.ease not in (1, 2, 3, 4) or not answer.review_id
                or any(a.review_id == answer.review_id for a in self.journal)):
            return None
        # A fresh answer after undo abandons the native redo branch.
        self.journal = list(self.events)
        self.journal.append(answer)
        self.events.append(answer)
        return self._apply(answer)

    def _apply(self, answer):
        self.ratings[answer.ease - 1] += 1
        self.cards[answer.card_id] = self.cards.get(answer.card_id, 0) + 1
        self.streak = 0 if answer.ease == 1 else self.streak + 1
        self.longest = max(self.longest, self.streak)
        if answer.award in self.awards:
            self.awards[answer.award] += 1
        medal = self.streak if self.streak in MEDALS else None
        if medal is not None:
            self.medals[medal] += 1
        return medal

    def reconcile(self, surviving_review_ids):
        """Rebuild from confirmed surviving review IDs, including native redo."""
        surviving = set(surviving_review_ids)
        # Keep undone events separately so a native redo can restore them.
        retained = [a for a in self.journal if a.review_id in surviving]
        if retained == self.events:
            return False
        journal = self.journal
        self.__init__()
        self.journal = journal
        for answer in retained:
            self.events.append(answer)
            self._apply(answer)
        return True
