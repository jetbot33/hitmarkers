"""Opt-in native Qt test. Call run() from a development Anki debug console
while on the deck list and not syncing. Does not touch collection/review state.
Paint intervals are not display presentation intervals. No per-frame logging.
"""
import json, math, time
from aqt import mw
from aqt.qt import QTimer
from .medals import MedalEffect, reward_duration
from .legend_native import warmup, cache_metrics
from .legend_motion import HOLD_START
_active=None
_running=False

def stats(values):
    a=sorted(values)
    if not a:return {'n':0}
    def q(p):return round(a[max(0,math.ceil(len(a)*p)-1)],3)
    return {'n':len(a),'median_ms':q(.5),'p95_ms':q(.95),'p99_ms':q(.99),'max_ms':q(1), 'over_8_33_ms':sum(x>8.33 for x in a),'over_16_67_ms':sum(x>16.67 for x in a)}

class MeasuredMedal(MedalEffect):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self.samples=[];self.trigger_ns=0
    def tick(self):
        if mw.state!='deckBrowser':
            self.stop(); self.finished(self); return
        super().tick()
    def paintEvent(self,event):
        before=time.perf_counter_ns();t=self.clock.elapsed() if self.clock.isValid() else -1
        super().paintEvent(event)
        after=time.perf_counter_ns()
        self.samples.append((t,before,(after-before)/1e6))

def run(repeats=3):
    """Print one JSON report after baseline, LEGEND, overlap, and warm repeats."""
    global _active, _running
    if _running:raise RuntimeError('Benchmark already running')
    if mw is None or mw.state!='deckBrowser':raise RuntimeError('Open deck list first; do not run during review or sync')
    repeats=int(repeats)
    if not 1<=repeats<=5:raise ValueError('repeats must be 1..5')
    t=time.perf_counter_ns(); warmup();preload_ms=(time.perf_counter_ns()-t)/1e6
    cases=[(label,kinds) for _ in range(repeats) for label,kinds in [('GODLIKE',(10,)),('LEGEND',('monumental',)),('OVERLAP',(10,'monumental'))]]
    report={'preload_call_ms':round(preload_ms,3),'cache':cache_metrics(),'device_pixel_ratio':mw.devicePixelRatioF(),'screen_hz_reported':mw.screen().refreshRate() if mw.screen() else None,'cases':[],'note':'Qt paint events; not compositor/display FPS. Preload may already be warm.'}
    _running=True
    def finish(effect,label):
        global _active
        # Do not include intentional static holds, stagger gaps or exit in active assembly FPS.
        rows=effect.samples; active=[r for r in rows if 0<=r[0]<(HOLD_START+100 if label=='OVERLAP' else HOLD_START if label=='LEGEND' else 1000)]
        intervals=[(b[1]-a[1])/1e6 for a,b in zip(active,active[1:])]
        hold=sum(1 for t,_,_ in rows if HOLD_START+50<=t<3450) if label=='LEGEND' else None
        report['cases'].append({'case':label,'first_paint_latency_ms':round((rows[0][1]-effect.trigger_ns)/1e6,3) if rows else None,'paint_work':stats([r[2] for r in active]),'active_paint_intervals':stats(intervals),'all_paint_work':stats([r[2] for r in rows]),'static_hold_paints':hold})
        _active=None
        QTimer.singleShot(250,next_case)
    def next_case():
        global _active, _running
        if mw.state!='deckBrowser':
            _running=False;print('LEGEND benchmark stopped: left deck list',json.dumps(report));return
        if not cases:
            _running=False;print('LEGEND benchmark',json.dumps(report,indent=2));return
        label,kinds=cases.pop(0)
        e=MeasuredMedal(mw,kinds,lambda widget:finish(widget,label),lambda:None)
        _active=e;e.trigger_ns=time.perf_counter_ns();e.start()
    next_case()
