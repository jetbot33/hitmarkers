"""Real Qt paint/geometry tests, no live collection or reviewer hooks."""
import importlib, json, math, os, sys, types, unittest
from pathlib import Path
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from PyQt6 import QtCore, QtGui, QtWidgets
ROOT=Path(__file__).resolve().parents[1]/'src'/'hitmarkers'
qt=types.ModuleType('aqt.qt')
for module in (QtCore, QtGui, QtWidgets):
    for name in dir(module):
        if name.startswith('Q'): setattr(qt,name,getattr(module,name))
qt.Qt=QtCore.Qt
sys.modules['aqt']=types.ModuleType('aqt');sys.modules['aqt.qt']=qt
package=types.ModuleType('_hm_legend_test');package.__path__=[str(ROOT)];sys.modules[package.__name__]=package
native=importlib.import_module(package.__name__+'.legend_native')
motion=importlib.import_module(package.__name__+'.legend_motion')
medals=importlib.import_module(package.__name__+'.medals')
app=QtWidgets.QApplication.instance() or QtWidgets.QApplication([])

class Clock:
    value=0
    def start(self): self.value=0
    def elapsed(self): return self.value
    def isValid(self): return True

class LegendTests(unittest.TestCase):
    def test_cache_and_timeline(self):
        full,mask,layers,reflection=native.warmup()
        self.assertIs(native.warmup()[0],full)
        self.assertEqual(full.size(),mask.size());self.assertEqual(full.size(),reflection.size())
        self.assertEqual((full.width(),full.height()),(435,455));self.assertEqual(len(layers),9)
        self.assertLess(native.cache_metrics()['image_bytes'],5*1024**2)
        for part,img,rect in layers:
            self.assertEqual((img.width(),img.height()),(int(rect.width()),int(rect.height())))
            for i in range(481):
                pose=motion.part_pose(part,i*1000/120)
                self.assertTrue(all(map(math.isfinite,pose)));self.assertTrue(0<=pose[-1]<=1)
            self.assertEqual(motion.part_pose(part,part['end']),(0,0,0,1,1))
    def test_native_frames(self):
        def frame(t,dpr):
            img=QtGui.QImage(180*dpr,180*dpr,QtGui.QImage.Format.Format_ARGB32_Premultiplied)
            img.setDevicePixelRatio(dpr);img.fill(QtCore.Qt.GlobalColor.transparent)
            p=QtGui.QPainter(img)
            try:
                p.translate(90,90);native.paint_legend(p,t)
            finally:p.end()
            return img
        for dpr in (1,2):
            for t in (0,32,90,180,420,700,1019,1020,1021,1100,1260,1400,1660,1700,2200,3499,3999):
                image=frame(t,dpr)
                if t>=1020:self.assertGreater(image.pixelColor(90*dpr,90*dpr).alpha(),0)
            self.assertEqual(frame(1700,dpr),frame(3499,dpr))
    def test_widget_hold_overlap_and_exit(self):
        parent=QtWidgets.QWidget();parent.resize(1200,700);parent.show()
        finished=[];effect=medals.MedalEffect(parent,('monumental',),finished.append,lambda:None)
        effect.clock=Clock();effect.start();effect.timer.stop()
        def at(t):effect.clock.value=t;effect.tick()
        at(1700);self.assertEqual(effect.timer.interval(),32)
        at(3499);self.assertEqual(effect.timer.interval(),1)
        at(3500);self.assertEqual(effect.timer.interval(),8)
        at(4000);self.assertEqual(finished,[effect]);self.assertFalse(effect.isVisible())
        finished=[];effect=medals.MedalEffect(parent,('monumental',),finished.append,lambda:None)
        effect.clock=Clock();effect.start();effect.timer.stop();at(1800)
        effect.add_rewards((10,));self.assertEqual(effect.timer.interval(),8)
        self.assertEqual(len(effect.entries),2)
        effect.drop_streak();self.assertEqual(effect.timer.interval(),32)
        parent.resize(900,600);at(2200);self.assertTrue(effect.isVisible())
        at(4000);self.assertEqual(finished,[effect]);parent.close()

if __name__=='__main__':unittest.main(verbosity=2)
