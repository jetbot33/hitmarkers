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
                if pose is not None:
                    self.assertTrue(all(map(math.isfinite,pose)));self.assertTrue(0<=pose[4]<=1)
            settled=motion.part_pose(part,motion.LOCK)
            self.assertEqual(settled[:5],(0,0,0,1,1))
        by_id={part['id']:part for part,_,_ in layers}
        for i in range(481):
            t=i*1000/120
            self.assertEqual(motion.part_pose(by_id['part-A-1'],t),motion.part_pose(by_id['part-A-3'],t))
        for key,spec in motion.METAL.items():
            start=spec[0]*motion.APPROACH_RATIO
            positions=[motion.approach(start+(motion.LOCK-start)*i/240,start) for i in range(241)]
            self.assertTrue(all(a>=b for a,b in zip(positions,positions[1:])))
            speed=[a-b for a,b in zip(positions,positions[1:])]
            self.assertTrue(all(b+1e-10>=a for a,b in zip(speed,speed[1:])))
            self.assertAlmostEqual(positions[-1],0)
            # Same launch speed, substantially larger acceleration than V12.
            h=.0001
            initial=.42/(1000-start)
            self.assertAlmostEqual((1-motion.approach(start+h,start))/h,initial,places=7)
            linear=.42*(motion.LOCK-start)/(1000-start)
            old_linear=.42*(960-start)/(1000-start)
            old_acceleration=2*(1-old_linear)/(960-start)**2
            self.assertGreater(2*(1-linear)/(motion.LOCK-start)**2,1.65*old_acceleration)
        rings=[motion.ring_pose(d) for d in range(401)]
        for j in (0,1):
            for axis in (0,1):
                self.assertTrue(all(b[j][axis]+1e-10>=a[j][axis] for a,b in zip(rings,rings[1:])))
        self.assertTrue(all(r[0]==r[1] for pair in rings for r in pair))
        self.assertEqual(rings[-1][0][:2],(286,286))
        self.assertEqual(rings[-1][1][:2],(308,308))
        self.assertEqual(motion.impact(motion.LOCK+motion.RECOIL),(1,1,0))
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
            for t in (0,32,90,180,420,700,879,880,881,935,1080,1160,1175,1260,1280,1420,1560,1720,2070,2200,3499,3999):
                image=frame(t,dpr)
                if t>=motion.LOCK:self.assertGreater(image.pixelColor(90*dpr,90*dpr).alpha(),0)
            self.assertEqual(frame(motion.HOLD_START,dpr),frame(3499,dpr))
            self.assertEqual(frame(motion.LOCK+400,dpr),frame(motion.SHINE_START,dpr))
            self.assertEqual(frame(1500,dpr),frame(motion.SHINE_START,dpr))
        self.assertEqual(motion.LOCK,880)
        self.assertEqual(motion.SHINE_START-motion.LOCK,680)
        self.assertEqual(motion.SHINE_END-motion.SHINE_START,510)
    def test_widget_hold_overlap_and_exit(self):
        parent=QtWidgets.QWidget();parent.resize(1200,700);parent.show()
        finished=[];effect=medals.MedalEffect(parent,('monumental',),finished.append,lambda:None)
        effect.clock=Clock();effect.start();effect.timer.stop()
        def at(t):effect.clock.value=t;effect.tick()
        at(motion.HOLD_START);self.assertEqual(effect.timer.interval(),32)
        at(3499);self.assertEqual(effect.timer.interval(),1)
        at(3500);self.assertEqual(effect.timer.interval(),8)
        at(4000);self.assertEqual(finished,[effect]);self.assertFalse(effect.isVisible())
        finished=[];effect=medals.MedalEffect(parent,('monumental',),finished.append,lambda:None)
        effect.clock=Clock();effect.start();effect.timer.stop();at(motion.HOLD_START+100)
        effect.add_rewards((10,));self.assertEqual(effect.timer.interval(),8)
        self.assertEqual(len(effect.entries),2)
        effect.drop_streak();self.assertEqual(effect.timer.interval(),32)
        parent.resize(900,600);at(2200);self.assertTrue(effect.isVisible())
        at(4000);self.assertEqual(finished,[effect]);parent.close()

if __name__=='__main__':unittest.main(verbosity=2)
