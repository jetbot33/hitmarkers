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

"""Synchronize progression HUDs with the supported Advanced Answer Sounds fork.

Observe playback handles only; never replace or control the sound add-on's audio.
"""
from time import monotonic

SOUND_PACKAGE = "1951446409"
POLL_MS = 16
FALLBACK_MIN = 0.45
FALLBACK_MAX = 3.0


def playback_started(current, previous):
    # This fork assigns a WaveObject while waiting, then a new PlayObject
    # (with play_id and is_playing) once simpleaudio has started playback.
    return (current is not None and current is not previous
            and hasattr(current, "play_id")
            and callable(getattr(current, "is_playing", None)))


def is_playing(handle):
    try:
        return bool(handle and handle.is_playing())
    except Exception:
        return False


def graduation_wait(audio, config, old_queue, new_queue):
    """Return the sound add-on's wait limit, or None if no sound is expected."""
    if audio is None or old_queue not in (0, 1) or new_queue != 2:
        return None
    try:
        grad = config["graduate"]
        if int(grad["enable"]) != 1 or not audio.sound_objs["graduate"]:
            return None
        return max(0.0, min(10.0, float(grad["wait_ease"])))
    except (AttributeError, KeyError, TypeError, ValueError):
        return None


class GraduationTiming:
    """One cancellable, non-blocking pending visual; no collection or audio writes."""

    def __init__(self, later, show, clock=monotonic):
        self.later = later
        self.show = show
        self.clock = clock
        self.generation = 0

    def cancel(self):
        self.generation += 1

    def start(self, kind, audio, previous, wait):
        self.cancel()
        generation = self.generation
        began = self.clock()
        answer = getattr(audio, "play_easy", None)
        # The sound add-on polls every 100 ms, with one final poll beyond
        # wait_ease. Allow additional scheduling slack, but never wait forever.
        deadline = None if wait is None else wait + 0.65

        def poll():
            if generation != self.generation:
                return
            elapsed = self.clock() - began
            if deadline is not None:
                current = getattr(audio, "play_grad", None)
                if playback_started(current, previous):
                    self.cancel()
                    self.show(kind, True)
                    return
                if elapsed < deadline:
                    self.later(POLL_MS, poll)
                    return
            if elapsed < FALLBACK_MIN or (elapsed < FALLBACK_MAX and is_playing(answer)):
                self.later(POLL_MS, poll)
                return
            self.cancel()
            self.show(kind, False)

        poll()
