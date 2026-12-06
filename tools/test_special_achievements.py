"""Special achievement boundary and native review-row tests."""
import importlib.util
import sys
import unittest
from pathlib import Path

path = Path(__file__).resolve().parents[1] / "src/hitmarkers/special_achievements.py"
spec = importlib.util.spec_from_file_location("special_achievements", path)
m = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = m
spec.loader.exec_module(m)
D = m.DAY_MS

def row(day, ease=3, kind=1, interval=10):
    return m.Review(day * D, ease, kind, interval)

class MedalTests(unittest.TestCase):
    def test_longshot_boundary(self):
        for r, expected in ((.65,"longshot"),(.65001,None),(None,None),(float("nan"),None),(-.1,None)):
            b = m.Snapshot(1,21,0,row(1),r)
            self.assertEqual(m.qualifies(b,row(22),30),expected)
        self.assertIsNone(m.qualifies(m.Snapshot(1,20,0,row(1),.2),row(22),30))
    def test_timeless_actual_time_and_priority(self):
        b = m.Snapshot(1,21,0,row(1),.5)
        self.assertEqual(m.qualifies(b,row(366),22),"timeless")
        self.assertEqual(m.qualifies(b,row(365),22),"longshot")
        self.assertIsNone(m.qualifies(m.Snapshot(1,21,0,row(1)),row(365),365))
    def test_deity_boundary_and_priority(self):
        b = m.Snapshot(1, 21, 0, row(1), .5)
        self.assertEqual(m.qualifies(b, row(1 + m.DEITY_DAYS - 1), 30), "timeless")
        for ease in (2, 3, 4):
            self.assertEqual(m.qualifies(b, row(1 + m.DEITY_DAYS, ease), 30), "deity")
        self.assertIsNone(m.qualifies(b, row(1 + m.DEITY_DAYS, 1), 30))
        self.assertIsNone(m.qualifies(b, row(1 + m.DEITY_DAYS, 3, 3), 30))
        self.assertEqual(m.qualifies(b, row(1 + m.DEITY_DAYS + 200), 30), "deity")

    def test_invalid_review(self):
        b = m.Snapshot(1,21,0,row(1),.5)
        for current in (row(1),row(366,1),row(366,3,3),row(366,3,4),row(366,3,5)):
            self.assertIsNone(m.qualifies(b,current,365))
    def test_comeback(self):
        h = (row(1,1),row(1,3,2),row(3),row(6))
        b = m.Snapshot(1,10,3,h[-1],None,h)
        self.assertEqual(m.qualifies(b,row(10),21),"comeback")
        self.assertIsNone(m.qualifies(b,row(10),20))
        self.assertIsNone(m.qualifies(m.Snapshot(1,10,2,h[-1],None,h),row(10),21))
        for history in ((row(1,1),row(3)),(row(1,1),row(3),row(3)),(row(1,1),row(3,1),row(6)),(row(1,1),row(3,3,1,21),row(6)),(row(1,1),row(3,3,3),row(6))):
            self.assertFalse(m.comeback(history,row(10)))

    def test_committed_native_row_and_undo(self):
        import sqlite3
        from types import SimpleNamespace
        connection=sqlite3.connect(":memory:")
        connection.execute("create table revlog(id integer,cid integer,ease integer,type integer,ivl integer)")
        connection.execute("insert into revlog values(?,?,?,?,?)",(D,1,3,1,21))
        class DB:
            def first(self, sql, *args):
                return connection.execute(sql,args).fetchone()
            def all(self, sql, *args):
                return connection.execute(sql,args).fetchall()
        class Stats:
            fsrs_enabled=True
            fsrs_retrievability=.5
            def HasField(self,field): return field=="fsrs_retrievability"
        col=SimpleNamespace(db=DB(),card_stats_data=lambda cid: Stats())
        card=SimpleNamespace(id=1,type=2,queue=2,odid=0,ivl=21,lapses=0,memory_state=object())
        before=m.capture(col,card)
        self.assertEqual(before.retrievability,.5)
        connection.execute("insert into revlog values(?,?,?,?,?)",(22*D,1,3,1,30))
        card.ivl=30
        self.assertEqual(m.committed_medal(col,before,card,3,22*D),"longshot")
        self.assertIsNone(m.committed_medal(col,before,card,4,22*D))
        connection.execute("delete from revlog where id=?",(22*D,))
        self.assertIsNone(m.committed_medal(col,before,card,3,22*D))
        card.odid=5
        self.assertIsNone(m.capture(col,card))

class QtTests(unittest.TestCase):
    def test_vector_frames(self):
        try:
            from PyQt6 import QtCore, QtGui, QtWidgets
        except ImportError:
            self.skipTest("PyQt6 unavailable")
        import types
        aqt=types.ModuleType("aqt")
        qt=types.ModuleType("aqt.qt")
        for module in (QtCore,QtGui,QtWidgets):
            for name in dir(module):
                if name.startswith("Q"):
                    setattr(qt,name,getattr(module,name))
        qt.Qt=QtCore.Qt
        sys.modules["aqt"]=aqt
        sys.modules["aqt.qt"]=qt
        app=QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
        art_spec=importlib.util.spec_from_file_location("special_art",path.with_name("special_art.py"))
        art=importlib.util.module_from_spec(art_spec)
        art_spec.loader.exec_module(art)
        self.assertTrue(art.deity_renderer().isValid())
        self.assertEqual(art.deity_renderer().viewBox().width(), 160)
        self.assertEqual(art.deity_renderer().viewBox().height(), 164)
        for kind in art.LABELS:
            for t in (0,32,90,160,220,320,480,900,3000):
                image=QtGui.QImage(120,120,QtGui.QImage.Format.Format_ARGB32_Premultiplied)
                image.fill(QtGui.QColor("transparent"))
                p=QtGui.QPainter(image)
                try:
                    p.translate(60,60)
                    art.paint_special(p,kind,t,1.)
                finally:
                    p.end()
                if t>=90:
                    self.assertGreater(image.pixelColor(60,60).alpha(),0)

if __name__=="__main__":
    unittest.main()
