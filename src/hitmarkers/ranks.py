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

"""Sequential rank decisions, stored in Anki's native answer custom data.

No second collection operation: the chosen scheduling state's custom_data
travels with Anki's normal answer transaction, including its undo and sync.
Other custom scheduling keys are preserved. If a state cannot be validated,
skip rank metadata and rewards rather than risk interrupting a review.
"""
import json
import math

KEY = "hmr"
MAX_BYTES = 100
AWARDS = {1:"promoted",2:"prestige",3:"master",4:"immortal"}
NEW, LEARNING, REVIEW, RELEARNING = "new","learning","review","relearning"

def qualification(interval, stability):
    """Cumulative qualifications, matching the approved historical replay."""
    if interval < 21:
        return 1
    if stability is None or not math.isfinite(stability):
        return 2
    if stability >= 180:
        return 4
    if stability >= 90:
        return 3
    return 2

def encode(rank, lapses, pending=False):
    return 10*int(lapses)+int(rank)+(5 if pending else 0)

def decode(value):
    if type(value) is not int or value < 0:
        raise ValueError("Unrecognized rank metadata")
    lapses, digit = divmod(value,10)
    if digit==5:
        raise ValueError("Invalid rank metadata")
    return digit%5, lapses, digit>=6

def step(old, new, rank, pending, ease, elapsed, interval, stability):
    """Return (earned rank, pending recovery, reward) for one answer."""
    qualified=qualification(interval,stability)
    if old in (NEW,LEARNING):
        if new==REVIEW and ease>1:
            return 1,False,"promoted"
        return 0,False,None
    if old==RELEARNING or pending:
        if new==REVIEW and ease>1:
            return min(max(rank,1),qualified),False,"recovered"
        return max(rank,1),True,None
    if old!=REVIEW:
        return rank,pending,None
    if ease==1:
        if new==RELEARNING:
            return max(rank,1),True,None
        if new==REVIEW:
            return min(max(rank,1),qualified),False,None
        return max(rank,1),False,None
    if new==REVIEW and elapsed>=1 and qualified>rank:
        rank=min(rank+1,4)
        return rank,False,AWARDS[rank]
    return rank,False,None

def _object(raw):
    value=json.loads(raw or "{}")
    if not isinstance(value,dict):
        raise ValueError("Custom data is not an object")
    return value

def _normal(state):
    k=state.WhichOneof("kind")
    if k=="normal":
        return state.normal
    if k=="filtered" and state.filtered.WhichOneof("kind")=="rescheduling":
        return state.filtered.rescheduling.original_state
    return None

def _stability(review):
    try:
        if not review.HasField("memory_state"): return None
        s=float(review.memory_state.stability)
        return s if math.isfinite(s) and s>0 else None
    except (AttributeError,ValueError,TypeError):
        return None

def prepare(reviewer,card):
    """Stage only rank metadata in each possible next state, before scheduling.

    Returns expected committed codes/awards by answer. No filesystem or DB
    changes here. Unsupported/incompatible custom data simply disables rewards
    for this answer; it must never prevent Anki from answering.
    """
    try:
        getter=getattr(reviewer,"get_scheduling_states",None)
        states=getter() if callable(getter) else reviewer._v3.states
        if not getattr(reviewer,"_states_mutated",True):
            return {}
        current=_normal(states.current)
        if current is None:
            return {}
        old=current.WhichOneof("kind")
        current_data=_object(card.custom_data)
        lapses=int(card.lapses)
        stability=getattr(getattr(card,"memory_state",None),"stability",None)
        baseline=qualification(card.ivl,stability)
        if KEY in current_data:
            rank,previous_lapses,pending=decode(current_data[KEY])
            # Reconcile reviews performed on a device without Hitmarkers.
            if old==REVIEW and (pending or previous_lapses!=lapses):
                rank,pending=min(max(1,rank),baseline),False
            elif old==RELEARNING:
                pending=True
        else:
            rank=baseline if old in (REVIEW,RELEARNING) else 0
            pending=old==RELEARNING
        if old in (NEW,LEARNING):
            rank,pending=0,False
        elif old in (REVIEW,RELEARNING):
            rank=max(1,rank)
        elapsed=int(current.review.elapsed_days) if old==REVIEW else 0
        staged=[]
        for ease,name in enumerate(("again","hard","good","easy"),1):
            state=getattr(states,name)
            normal=_normal(state)
            if normal is None:
                continue
            new=normal.WhichOneof("kind")
            if new==REVIEW:
                review=normal.review
            elif new==RELEARNING:
                review=normal.relearning.review
            else:
                review=None
            iv=int(review.scheduled_days) if review is not None else 0
            s=_stability(review) if review is not None else None
            new_lapses=int(review.lapses) if review is not None else lapses
            next_rank,next_pending,award=step(old,new,rank,pending,ease,elapsed,iv,s)
            code=encode(next_rank,new_lapses,next_pending)
            # Preserve the answer-specific payload of custom schedulers.
            data=_object(state.custom_data) if state.HasField("custom_data") else dict(current_data)
            if KEY in data and data[KEY]!=current_data.get(KEY):
                return {}
            data[KEY]=code
            raw=json.dumps(data,separators=(",",":"),ensure_ascii=False,allow_nan=False)
            if len(raw.encode("utf-8"))>MAX_BYTES:
                return {}
            staged.append((ease,state,raw,code,award))
        # Validation is complete before any state is changed.
        for _,state,raw,_,_ in staged:
            state.custom_data=raw
        return {ease:(code,award) for ease,_,_,code,award in staged}
    except (AttributeError,ValueError,TypeError,OverflowError,KeyError):
        return {}

def committed_award(plan,card,ease):
    """Only show a reward when the scheduler actually persisted our decision."""
    try:
        code,award=plan[ease]
        if _object(card.custom_data).get(KEY)==code:
            return award
    except (AttributeError,KeyError,ValueError,TypeError):
        pass
    return None
