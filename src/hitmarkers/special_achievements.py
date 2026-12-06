"""Read-only special achievement qualification. Independent of Qt and FSRS scheduling.

Anki revlog IDs are UTC milliseconds. Types: learning=0, review=1,
relearning=2, filtered=3, manual=4, rescheduled=5.
"""
from dataclasses import dataclass
from math import isfinite

DAY_MS = 86_400_000
LONGSHOT_MAX = 0.65
MATURE_DAYS = 21
TIMELESS_DAYS = 365
MONUMENTAL_DAYS = 2 * TIMELESS_DAYS
DEITY_DAYS = 20 * 365
COMEBACK_LAPSES = 3
COMEBACK_SUCCESSES = 3
HISTORY_LIMIT = 64

@dataclass(frozen=True)
class Review:
    id: int
    ease: int
    kind: int
    interval: int

@dataclass(frozen=True)
class Snapshot:
    cid: int
    interval: int
    lapses: int
    previous: Review
    retrievability: float | None = None
    recovery: tuple[Review, ...] = ()

def qualifies_all(before, current, new_interval):
    """At most one regular medal and one highest retention medal per review."""
    if before is None or current.kind != 1 or current.ease not in (2, 3, 4):
        return ()
    elapsed = current.id - before.previous.id
    if elapsed < DAY_MS:
        return ()
    regular = None
    if (before.lapses >= COMEBACK_LAPSES
            and before.interval < MATURE_DAYS <= new_interval
            and comeback(before.recovery, current)):
        regular = "comeback"
    else:
        r = before.retrievability
        if (before.interval >= MATURE_DAYS and r is not None
                and isfinite(r) and 0 <= r <= LONGSHOT_MAX):
            regular = "longshot"
    retention = None
    if elapsed >= DEITY_DAYS * DAY_MS:
        retention = "deity"
    elif elapsed >= MONUMENTAL_DAYS * DAY_MS:
        retention = "monumental"
    elif elapsed >= TIMELESS_DAYS * DAY_MS:
        retention = "timeless"
    return tuple(k for k in (regular, retention) if k is not None)

def qualifies(before, current, new_interval):
    """Legacy single-award caller receives the highest priority reward."""
    awards = qualifies_all(before, current, new_interval)
    return awards[-1] if awards else None

def comeback(history, current):
    """At least three distinct, day-separated normal recalls after a lapse.

    Relearning passes do not count. A subsequent failure, early/filtered
    review, manual reschedule, or earlier maturity crossing disqualifies.
    A bounded history that cannot establish a lapse fails closed.
    """
    if not history or len(history) >= HISTORY_LIMIT:
        return False
    lapse, *rest = history
    if lapse.kind != 1 or lapse.ease != 1:
        return False
    last = lapse.id
    successes = 0
    for row in (*rest, current):
        if row.kind == 2:
            # Relearning steps may occur between the lapse and first recall.
            last = row.id
            continue
        if row.kind != 1 or row.ease not in (2, 3, 4):
            return False
        if row.id - last < DAY_MS:
            return False
        if row is not current and row.interval >= MATURE_DAYS:
            return False
        successes += 1
        last = row.id
    return successes >= COMEBACK_SUCCESSES

def capture(col, card):
    """Snapshot native values before Anki mutates the card. Read-only."""
    try:
        if card.type != 2 or card.queue != 2 or getattr(card, "odid", 0):
            return None
        raw = col.db.first(
            "select id,ease,type,ivl from revlog where cid=? order by id desc limit 1",
            card.id)
        if not raw:
            return None
        previous = Review(*raw)
        if previous.kind not in (0, 1, 2) or previous.ease not in (1, 2, 3, 4):
            return None
        interval, lapses = int(card.ivl), int(card.lapses)
        r = None
        if interval >= MATURE_DAYS and getattr(card, "memory_state", None) is not None:
            try:
                stats = col.card_stats_data(card.id)
                if stats.fsrs_enabled and stats.HasField("fsrs_retrievability"):
                    r = float(stats.fsrs_retrievability)
            except Exception:
                # Unsupported native API must not disable other awards or reviews.
                pass
        history = ()
        if lapses >= COMEBACK_LAPSES and interval < MATURE_DAYS:
            rows = col.db.all(
                "select id,ease,type,ivl from revlog where cid=? order by id desc limit ?",
                card.id, HISTORY_LIMIT)
            recovery = []
            for raw in rows:
                row = Review(*raw)
                recovery.append(row)
                if row.kind == 1 and row.ease == 1:
                    history = tuple(reversed(recovery))
                    break
        return Snapshot(card.id, interval, lapses, previous, r, history)
    except Exception:
        return None

def committed_medals(col, before, card, ease, review_id):
    """Verify the native answer row exists; never write collection data."""
    try:
        if (before is None or before.cid != card.id or card.type != 2
                or card.queue != 2 or not review_id or review_id <= before.previous.id):
            return ()
        raw = col.db.first(
            "select id,ease,type,ivl from revlog where id=? and cid=?",
            review_id, card.id)
        if not raw or raw[1] != ease:
            return ()
        return qualifies_all(before, Review(*raw), int(card.ivl))
    except Exception:
        return ()


def committed_medal(col, before, card, ease, review_id):
    awards = committed_medals(col, before, card, ease, review_id)
    return awards[-1] if awards else None
