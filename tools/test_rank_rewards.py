"""Isolated rank logic, native Anki undo and offscreen Qt smoke tests.

Run from the repository root with python tools/test_rank_rewards.py.
The native tests use a temporary collection, never the user's collection.
"""
import importlib.util
import json
import os
from pathlib import Path
import sys
import tempfile
import types
import unittest

ROOT=Path(__file__).resolve().parents[1]/"src"/"hitmarkers"
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")

def load(name):
    spec=importlib.util.spec_from_file_location(name,ROOT/(name+".py"))
    m=importlib.util.module_from_spec(spec)
    sys.modules[name]=m
    spec.loader.exec_module(m)
    return m

r=load("ranks")

class State:
    def __init__(self,kind,interval=0,stability=None,lapses=0,elapsed=1,custom=None):
        self.normal=types.SimpleNamespace(WhichOneof=lambda k:kind)
        review=types.SimpleNamespace(scheduled_days=interval,lapses=lapses,elapsed_days=elapsed,
            memory_state=types.SimpleNamespace(stability=stability),HasField=lambda k:stability is not None)
        self.normal.review=review
        self.normal.relearning=types.SimpleNamespace(review=review)
        self.custom_data=custom or ""
        self.custom_set=custom is not None
    def WhichOneof(self,k): return "normal"
    def HasField(self,k): return self.custom_set

def fixture(old="review",rank=1,elapsed=2,iv=21,s=90,lapses=0,raw=None):
    oldraw=raw if raw is not None else json.dumps({"hmr":r.encode(rank,lapses),"other":7})
    card=types.SimpleNamespace(custom_data=oldraw,lapses=lapses,ivl=iv,memory_state=types.SimpleNamespace(stability=s))
    states=types.SimpleNamespace(current=State(old,iv,s,lapses,elapsed),
        again=State("relearning",1,4,lapses+1),hard=State("review",21,90,lapses),
        good=State("review",200,220,lapses),easy=State("review",1000,900,lapses))
    reviewer=types.SimpleNamespace(get_scheduling_states=lambda:states,_states_mutated=True)
    return reviewer,card,states

class RankTests(unittest.TestCase):
    def test_grad_no_skip(self):
        self.assertEqual(r.step("new","review",0,False,4,0,300,500),(1,False,"promoted"))
    def test_failed_new_no_rank(self):
        self.assertEqual(r.step("new","review",0,False,1,0,1,1),(0,False,None))
        self.assertEqual(r.step("review","review",0,False,3,1,22,100),(1,False,"promoted"))
    def test_sequential(self):
        for rank in (1,2,3):
            self.assertEqual(r.step("review","review",rank,False,4,10,300,500),(rank+1,False,r.AWARDS[rank+1]))
    def test_thresholds(self):
        for iv,s,want in [(20,200,1),(21,89.99,2),(21,90,3),(21,179.99,3),(21,180,4),(21,None,2)]:
            self.assertEqual(r.qualification(iv,s),want)
    def test_no_same_day(self):
        self.assertEqual(r.step("review","review",1,False,3,0,200,500),(1,False,None))
    def test_success_maintains(self):
        self.assertEqual(r.step("review","review",4,False,2,2,10,4),(4,False,None))
    def test_lapse_and_recovery(self):
        self.assertEqual(r.step("review","relearning",4,False,1,12,2,5),(4,True,None))
        self.assertEqual(r.step("relearning","review",4,True,3,0,45,50),(2,False,"recovered"))
        self.assertEqual(r.step("review","review",2,False,1,12,1,4),(1,False,None))
        self.assertEqual(r.step("relearning","review",1,True,4,0,200,500),(1,False,"recovered"))
    def test_metadata(self):
        reviewer,card,states=fixture()
        plan=r.prepare(reviewer,card)
        self.assertEqual(plan[3],(2,"prestige"))
        data=json.loads(states.good.custom_data)
        self.assertEqual(data,{"hmr":2,"other":7})
        self.assertIsNone(r.committed_award(plan,card,3))
        card.custom_data=states.good.custom_data
        self.assertEqual(r.committed_award(plan,card,3),"prestige")
    def test_existing_card_silent(self):
        reviewer,card,states=fixture(raw="{}",iv=200,s=500)
        self.assertEqual(r.prepare(reviewer,card)[3],(4,None))
    def test_preserve_custom_scheduler(self):
        reviewer,card,states=fixture()
        states.good.custom_set=True
        states.good.custom_data='{"other":9}'
        r.prepare(reviewer,card)
        self.assertEqual(json.loads(states.good.custom_data),{"other":9,"hmr":2})
    def test_reject_invalid_or_full_data(self):
        for raw in ['[]','{"x":"'+100*"x"+'"}','{"toolongkey":1}','{"hmr":"foreign"}']:
            reviewer,card,states=fixture(raw=raw)
            self.assertEqual(r.prepare(reviewer,card),{})
            self.assertEqual(states.good.custom_data,"")
    def test_remote_lapse(self):
        reviewer,card,states=fixture(raw='{"hmr":4}',iv=5,s=6,lapses=1)
        # Silent downrank, then one new successful promotion at most.
        self.assertEqual(r.prepare(reviewer,card)[3],(12,"prestige"))
    def test_preview_only(self):
        reviewer,card,states=fixture()
        states.current.WhichOneof=lambda k:"filtered"
        states.current.filtered=types.SimpleNamespace(WhichOneof=lambda k:"preview")
        self.assertEqual(r.prepare(reviewer,card),{})
    def test_storage_roundtrip(self):
        for rank in range(1,5):
            for lapses in (0,1,12):
                for pending in (False,True):
                    self.assertEqual(r.decode(r.encode(rank,lapses,pending)),(rank,lapses,pending))

class NativeAnkiTests(unittest.TestCase):
    def test_native_answer_and_undo(self):
        try:
            from anki.collection import Collection
            from anki.cards import Card
            from anki.scheduler.v3 import CardAnswer
        except ImportError:
            self.skipTest("Anki Python package unavailable")
        with tempfile.TemporaryDirectory() as tmp:
            col=Collection(str(Path(tmp)/"test.anki2"))
            try:
                nt=col.models.by_name("Basic")
                note=col.new_note(nt); note.fields[0]="Rank test"; note.fields[1]="Answer"
                col.add_note(note,col.decks.id("Default"))
                q=col.sched.get_queued_cards().cards[0]
                card=Card(col,backend_card=q.card); card.start_timer()
                states=q.states; states.current.custom_data=card.custom_data
                reviewer=types.SimpleNamespace(get_scheduling_states=lambda:states,_states_mutated=True)
                # A normal answer must remain byte-identical outside custom data.
                original=type(states)(); original.CopyFrom(states)
                plan=r.prepare(reviewer,card)
                self.assertIn(4,plan)
                for name in ("again","hard","good","easy"):
                    a=type(states.again)(); a.CopyFrom(getattr(states,name)); a.ClearField("custom_data")
                    b=type(states.again)(); b.CopyFrom(getattr(original,name)); b.ClearField("custom_data")
                    self.assertEqual(a.SerializeToString(),b.SerializeToString())
                answer=col.sched.build_answer(card=card,states=states,rating=CardAnswer.EASY)
                col.sched.answer_card(answer); card.load()
                self.assertEqual(r.committed_award(plan,card,4),"promoted")
                self.assertEqual(json.loads(card.custom_data)["hmr"],1)
                col.undo(); card.load()
                self.assertNotIn("hmr",json.loads(card.custom_data or "{}"))
            finally:
                col.close()

class QtTests(unittest.TestCase):
    def test_all_rank_frames(self):
        try:
            from PyQt6 import QtCore, QtGui, QtWidgets
        except ImportError:
            self.skipTest("PyQt6 unavailable")
        # Standalone offscreen test: use genuine Qt types, not fake painters.
        aqt=types.ModuleType("aqt"); qt=types.ModuleType("aqt.qt")
        for module in (QtCore,QtGui,QtWidgets):
            for name in dir(module):
                if name.startswith("Q"):
                    setattr(qt,name,getattr(module,name))
        qt.Qt=QtCore.Qt
        sys.modules["aqt"]=aqt;sys.modules["aqt.qt"]=qt
        app=QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
        a=load("rank_art")
        for kind,duration in a.DURATIONS.items():
            for t in range(0,duration+1,24):
                img=QtGui.QImage(400,196,QtGui.QImage.Format.Format_ARGB32_Premultiplied)
                img.fill(QtGui.QColor("transparent"))
                p=QtGui.QPainter(img)
                try:
                    p.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
                    p.translate(95,92)
                    a.paint_rank(p,kind,t)
                    p.translate(-63,-50)
                    a.paint_banner_sheen(p,kind,t,1.,a.path("M20 0H304L318 14V86L304 100H0V20Z"))
                finally:
                    p.end()
                if t>=1000 and t<duration-500:
                    self.assertGreater(img.pixelColor(95,92).alpha()+img.pixelColor(95,80).alpha()+img.pixelColor(95,70).alpha()+img.pixelColor(95,100).alpha(),0)

if __name__=="__main__":
    unittest.main(verbosity=2)
