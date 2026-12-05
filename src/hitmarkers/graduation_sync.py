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

Observe native graduation playback. For non-native Prestige rewards, play
a separate instance of the configured graduation sound without changing the sound add-on.
"""
from time import monotonic
from struct import iter_unpack
from math import ceil
from random import choice
from types import SimpleNamespace

SOUND_PACKAGE = "1951446409"
POLL_MS = 16
FALLBACK_MIN = 0.45
FALLBACK_MAX = 3.0
PLAYBACK_GRACE = 5.0
MAX_LEAD_SECONDS = 3.0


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


def graduate_waves(audio):
    try:
        return tuple(audio.sound_objs["graduate"])
    except (AttributeError, KeyError, TypeError):
        return ()


def audible_lead(wave):
    """Estimate silent/near-silent PCM lead-in in 10 ms windows.

    Only the verified simpleaudio PCM formats are supported. This is not a
    measurement of speaker latency; unsupported/ambiguous audio uses zero.
    """
    try:
        width = wave.bytes_per_sample
        rate = int(wave.sample_rate)
        channels = int(wave.num_channels)
        if width not in (1, 2) or rate <= 0 or channels <= 0:
            return 0.0
        data = memoryview(wave.audio_data)
        frames = min(len(data) // (width * channels), int(rate * MAX_LEAD_SECONDS))
        block = max(1, rate // 100)
        threshold = 327 if width == 2 else 2  # about 1% full-scale
        for frame in range(0, frames, block):
            chunk = data[frame * channels * width:min(frame + block, frames) * channels * width]
            if width == 2:
                samples = (v[0] for v in iter_unpack("<h", chunk))
            else:
                samples = (v - 128 for v in chunk)
            if any(abs(v) >= threshold for v in samples):
                return frame / rate
    except (AttributeError, TypeError, ValueError, OverflowError, BufferError):
        return 0.0
    return 0.0  # entirely silent or onset beyond the bounded scan


class GraduationTiming:
    """One cancellable, non-blocking pending reward; no collection writes."""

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
        # The sound add-on's progress timer may be deferred by Anki. Its
        # configured wait is not a wall-clock deadline. Only abandon an
        # expected sound after a bounded grace period, not the nominal delay.
        deadline = None if wait is None else wait + PLAYBACK_GRACE
        waves = graduate_waves(audio) if deadline is not None else ()
        selected = [waves[0] if len(waves) == 1 else None]

        def emit(synced):
            if generation == self.generation:
                self.cancel()
                self.show(kind, synced)

        def poll():
            if generation != self.generation:
                return
            elapsed = self.clock() - began
            if deadline is not None:
                current = getattr(audio, "play_grad", None)
                if playback_started(current, previous):
                    detected = self.clock()
                    lead = audible_lead(selected[0]) if selected[0] is not None else 0.0
                    remaining = lead - (self.clock() - detected)
                    if remaining > 0:
                        self.later(ceil(remaining * 1000), lambda: emit(True))
                    else:
                        emit(True)
                    return
                if any(current is wave for wave in waves):
                    selected[0] = current
                if elapsed < deadline:
                    self.later(POLL_MS, poll)
                    return
            if elapsed < FALLBACK_MIN or (elapsed < FALLBACK_MAX and is_playing(answer)):
                self.later(POLL_MS, poll)
                return
            emit(False)

        poll()

    def start_reward(self, kind, audio, previous, wait, config, old_queue, new_queue):
        if kind in ("prestige", "master", "immortal") and old_queue not in (0, 1) and new_queue == 2:
            self.start_prestige(audio, config, kind)
        else:
            self.start(kind, audio, previous, wait)

    def start_prestige(self, audio, config, kind="prestige"):
        """Play the configured graduation sound for a non-native mastery event."""
        try:
            grad = config["graduate"]
            waves = graduate_waves(audio)
            if int(grad["enable"]) != 1 or not waves:
                raise ValueError("Graduation audio unavailable")
            wave, volume = choice(waves), grad["volume"]
        except (KeyError, TypeError, ValueError, AttributeError):
            self.start(kind, audio, None, None)
            return
        self.cancel()
        generation = self.generation
        began = self.clock()
        answer = getattr(audio, "play_easy", None)

        def play():
            if generation != self.generation:
                return
            if is_playing(answer) and self.clock() - began < FALLBACK_MAX:
                self.later(POLL_MS, play)
                return
            # Keep the handle private: never replace Advanced Answer Sounds'
            # native play_grad or play_easy globals.
            try:
                handle = wave.play(volume)
                if not playback_started(handle, None):
                    raise ValueError("No playback handle")
            except Exception:
                self.cancel()
                self.show(kind, False)
                return
            proxy = SimpleNamespace(sound_objs={"graduate": [wave]}, play_grad=handle)
            self.start(kind, proxy, None, 0.0)

        play()


def install_audio_preview(mw):
    """One-click real sound + reward HUDs, without scheduling a card."""
    import random
    import sys
    from types import SimpleNamespace
    from aqt.qt import QAction, QTimer
    from aqt.utils import tooltip
    from .achievements import AchievementEffect

    actions = {kind: QAction("Hitmarkers: Test " + ("Specialist" if kind == "prestige" else kind.title()) + " audio", mw)
               for kind in ("recovered", "prestige")}
    active = [None]

    def enable_actions(enabled):
        for action in actions.values():
            action.setEnabled(enabled)

    def finished(effect):
        if active[0] is effect:
            active[0] = None
        enable_actions(True)

    def run(kind):
        if mw.state == "review":
            tooltip("Finish or leave the reviewer before testing graduation audio.")
            return
        audio = sys.modules.get(SOUND_PACKAGE)
        waves = graduate_waves(audio)
        try:
            config = mw.addonManager.getConfig(SOUND_PACKAGE)["graduate"]
            if not waves or not int(config["enable"]):
                raise ValueError("Graduation sound is unavailable or disabled.")
            wave = random.choice(waves)
            volume = config["volume"]
            enable_actions(False)
            proxy = SimpleNamespace(sound_objs={"graduate": [wave]}, play_grad=wave)

            def show(kind, synced):
                if not synced:
                    enable_actions(True)
                    tooltip("Graduation playback could not be detected.")
                    return
                effect = AchievementEffect(mw, kind, finished)
                active[0] = effect
                effect.start()

            timing = GraduationTiming(QTimer.singleShot, show)
            if kind == "prestige":
                timing.start_prestige(proxy, {"graduate": config})
            else:
                proxy.play_grad = wave.play(volume)
                timing.start(kind, proxy, None, 0.0)
        except Exception as exc:
            enable_actions(True)
            tooltip("Graduation preview unavailable: " + type(exc).__name__)

    for kind, action in actions.items():
        action.triggered.connect(lambda checked=False, k=kind: run(k))
        mw.form.menuTools.addAction(action)
