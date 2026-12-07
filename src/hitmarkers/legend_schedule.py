"""Conservative LEGEND-only static optimization; other reward behavior stays unchanged."""
ACTIVE_MS = 8
LAYOUT_POLL_MS = 32
from .legend_motion import HOLD_START, FADE_START

def static_legend(entries, now, duration, kind='monumental'):
    # Future staggered entries and any concurrent visible reward defeat the hold.
    live = [(k, start) for k, start in entries if now < start + duration(k)]
    if len(live) != 1 or live[0][0] != kind:
        return None
    k, start = live[0]
    if HOLD_START <= now-start < FADE_START:
        return (k, start, min(LAYOUT_POLL_MS, max(1, start+FADE_START-now)))
    return None
