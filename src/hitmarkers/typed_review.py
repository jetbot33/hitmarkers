"""Hitmarkers typed-answer receiver. Communication only; no scheduling or rewards."""
import json
import re
import secrets
from dataclasses import dataclass
from typing import Optional

PREFIX = 'hitmarkers:typed:v1:'
NAMESPACE = 'hitmarkers:typed:'
KEYS = ('ok', 'typo', 'uncertain', 'bad')
MAX_MESSAGE = 4096
MAX_UNITS = 1000  # Proposed defensive limit, not part of the sender contract.
TOKEN_RE = re.compile(r'[0-9a-f]{32}', re.ASCII)


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('duplicate key')
        result[key] = value
    return result


@dataclass(frozen=True)
class Counts:
    ok: int
    typo: int
    uncertain: int
    bad: int

    @property
    def aggregate(self):
        accepted = self.ok + self.typo
        if accepted:
            return 'partial' if self.uncertain + self.bad else 'correct'
        return 'uncertain' if self.uncertain else 'incorrect'


class Receiver:
    """One answer render, at most one result; identity is checked by caller."""
    def __init__(self):
        self.invalidate()

    def invalidate(self):
        self.token = None
        self.card_id = None
        self.result: Optional[Counts] = None

    def begin_answer(self, card_id):
        self.invalidate()
        self.card_id = card_id
        self.token = secrets.token_hex(16)
        return '<span id="hitmarkers-typed-review-token" data-token="' + self.token + '" hidden></span>'

    def receive(self, message, *, active_reviewer, answer_phase, card_id):
        """Return True only for newly accepted result; no side effects on rejection."""
        if not (active_reviewer and answer_phase and self.token and self.result is None and card_id == self.card_id):
            return False
        if not isinstance(message, str) or len(message) > MAX_MESSAGE or not message.startswith(PREFIX):
            return False
        try:
            data = json.loads(message[len(PREFIX):], object_pairs_hook=unique_object)
            if type(data) is not dict or set(data) != {'token', 'counts'}:
                return False
            token = data['token']
            if type(token) is not str or not TOKEN_RE.fullmatch(token) or token != self.token:
                return False
            counts = data['counts']
            if type(counts) is not dict or set(counts) != set(KEYS):
                return False
            if any(type(counts[k]) is not int or not 0 <= counts[k] <= MAX_UNITS for k in KEYS):
                return False
            if not 1 <= sum(counts.values()) <= MAX_UNITS:
                return False
            self.result = Counts(**counts)
            return True
        except (ValueError, TypeError, RecursionError):
            return False


# Test-phase rollout: no token is injected into production or unrelated templates.
TEST_NOTE_TYPE = "Japanese Vocabulary - Smart Answer Test"
TEST_TEMPLATE = "Word -> Meaning"
receiver = Receiver()
_installed = False


def install():
    """Register supported reviewer hooks once. Fail closed on unsupported Anki."""
    global _installed
    if _installed:
        return True
    try:
        import aqt
        from aqt import gui_hooks
        from aqt.reviewer import Reviewer
        hooks = [gui_hooks.card_will_show, gui_hooks.webview_did_receive_js_message,
                 gui_hooks.reviewer_did_answer_card, gui_hooks.state_will_change,
                 gui_hooks.state_did_undo, gui_hooks.reviewer_will_end]
    except (ImportError, AttributeError):
        return False

    def active():
        mw = aqt.mw
        if mw is not None and mw.state == "review":
            reviewer = mw.reviewer
            if isinstance(reviewer, Reviewer):
                return reviewer
        return None

    def show(html, card, kind):
        if kind not in ("reviewQuestion", "reviewAnswer"):
            return html
        receiver.invalidate()
        if kind != "reviewAnswer":
            return html
        try:
            reviewer = active()
            if (reviewer is None or reviewer.state != "answer" or
                    reviewer.card is None or reviewer.card.id != card.id):
                return html
            if (card.note_type()["name"] != TEST_NOTE_TYPE or
                    card.template()["name"] != TEST_TEMPLATE):
                return html
            return receiver.begin_answer(card.id) + html
        except Exception:
            receiver.invalidate()
            return html

    def message(handled, message, context):
        if handled[0] or not isinstance(message, str) or not message.startswith(NAMESPACE):
            return handled
        try:
            reviewer = active()
            if reviewer is not None and context is reviewer and reviewer.card is not None:
                accepted = receiver.receive(message, active_reviewer=True,
                                            answer_phase=reviewer.state == "answer",
                                            card_id=reviewer.card.id)
                if accepted:
                    # Temporary test-only diagnostic; remove after live verification.
                    from aqt.utils import tooltip
                    result = receiver.result
                    tooltip(
                        f"Hitmarkers test: RESULT RECEIVED — {result.aggregate.upper()}<br>"
                        f"Correct: {result.ok} · Typo: {result.typo} · "
                        f"Uncertain: {result.uncertain} · Incorrect: {result.bad}",
                        period=5000,
                    )
        except Exception:
            # Do not let a typed-answer integration break the reviewer.
            pass
        # Consume our namespace, even for invalid/stale/unknown-version messages.
        return (True, None)

    def answered(reviewer, card, ease):
        receiver.invalidate()

    def state_changed(new, old):
        if old == "review" and new != "review":
            receiver.invalidate()

    def undo(changes):
        receiver.invalidate()

    def ended():
        receiver.invalidate()

    registered = []
    try:
        for hook, callback in zip(hooks, (show, message, answered, state_changed, undo, ended)):
            hook.append(callback)
            registered.append((hook, callback))
    except Exception:
        for hook, callback in reversed(registered):
            hook.remove(callback)
        receiver.invalidate()
        return False
    _installed = True
    return True
