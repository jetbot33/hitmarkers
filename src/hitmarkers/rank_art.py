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

"""Native Qt port of the approved compact-eagle rank preview.

All geometry is in the existing HUD's logical coordinate system. No webview,
image assets, network, collection writes, or additional timers are required.
"""
from functools import lru_cache
from math import sin, cos, pi
import re

from aqt.qt import (
    QColor, QBrush, QLinearGradient, QRadialGradient, QPainterPath,
    QPainterPathStroker, QPen, QRectF, Qt,
)

DURATIONS = {"promoted": 3500, "prestige": 4500, "master": 4800, "immortal": 5200}
SHEEN_START = {"promoted": 1450, "prestige": 1750, "master": 1750, "immortal": 2200}
RANK_INDEX = {"promoted": 0, "prestige": 1, "master": 2, "immortal": 3}
SHEEN_DURATION = 580

def unit(x):
    return min(1., max(0., x))

def ease(x):
    return 1 - (1 - unit(x)) ** 3

def smooth(x):
    x = unit(x)
    return x*x*(3-2*x)

def curve(t, points):
    if t <= points[0][0]:
        return points[0][1]
    for (a, x), (b, y) in zip(points, points[1:]):
        if t <= b:
            return x+(y-x)*smooth((t-a)/(b-a))
    return points[-1][1]

def heavy(u, d):
    return curve(unit(u), ((0,d),(.2,d*.87),(.68,0),(.82,-1.4),(1,0)))

def color(s):
    if len(s) == 9:
        return QColor(int(s[1:3],16),int(s[3:5],16),int(s[5:7],16),int(s[7:9],16))
    return QColor(s)

def gradient(x0,y0,x1,y1,stops):
    g=QLinearGradient(x0,y0,x1,y1)
    for pos,c in stops:
        g.setColorAt(pos,color(c))
    return QBrush(g)

def gold():
    return gradient(-24,-45,23,45,((0,"#fff2c9"),(.19,"#ebc26f"),(.42,"#ab7626"),(.58,"#f7d891"),(.78,"#c99a43"),(1,"#80591d")))

def dense():
    return gradient(-22,-42,24,43,((0,"#fff2cc"),(.18,"#e2bd75"),(.38,"#936127"),(.53,"#f3d18d"),(.71,"#bd8840"),(1,"#67451e")))

def edge():
    return gradient(-25,-44,23,43,((0,"#fff0c7"),(.27,"#d7ae65"),(.48,"#9a682d"),(.68,"#f1d49b"),(1,"#976a32")))

def bright():
    return gradient(-30,-40,30,45,((0,"#fff7df"),(.35,"#edce88"),(.5,"#ac7b35"),(.73,"#f4dca4"),(1,"#b3843b")))

def armor():
    return gradient(-24,-37,24,37,((0,"#51432d"),(.45,"#25221d"),(1,"#0e1116")))

def brush(v):
    return QBrush(color(v)) if isinstance(v,str) else v

@lru_cache(maxsize=256)
def path(s):
    """Only the absolute M/L/H/V/Q/Z commands used by the approved artwork."""
    tokens=re.findall(r"[MLHVQZ]|-?(?:\d+(?:\.\d*)?|\.\d+)",s)
    p=QPainterPath()
    i=0
    while i<len(tokens):
        cmd=tokens[i]; i+=1
        n={"M":2,"L":2,"H":1,"V":1,"Q":4,"Z":0}[cmd]
        a=list(map(float,tokens[i:i+n])); i+=n
        if cmd=="M": p.moveTo(*a)
        elif cmd=="L": p.lineTo(*a)
        elif cmd=="H": p.lineTo(a[0],p.currentPosition().y())
        elif cmd=="V": p.lineTo(p.currentPosition().x(),a[0])
        elif cmd=="Q": p.quadTo(*a)
        else: p.closeSubpath()
    return p

def vertex(r,i):
    return r*sin(i*pi/3),-r*cos(i*pi/3)

@lru_cache(maxsize=32)
def hexagon(r):
    p=QPainterPath()
    p.moveTo(*vertex(r,0))
    for i in range(1,6): p.lineTo(*vertex(r,i))
    p.closeSubpath()
    return p

class Art:
    def __init__(self,p,track=False):
        self.p=p
        self.track=track
        self.base_inverse=p.transform().inverted()[0]
        self.mask=QPainterPath()

    def draw(self,shape,fill=None,stroke=None,width=1.,dark=False):
        p=self.p
        q=path(shape) if isinstance(shape,str) else shape
        if fill is not None:
            p.fillPath(q,brush(fill))
            if self.track:
                mapped=self.base_inverse.map(p.transform().map(q))
                self.mask=self.mask.subtracted(mapped) if dark else self.mask.united(mapped)
        if stroke is not None:
            pen=QPen(brush(stroke),width)
            pen.setJoinStyle(Qt.PenJoinStyle.MiterJoin)
            pen.setCapStyle(Qt.PenCapStyle.FlatCap)
            p.strokePath(q,pen)
            if self.track:
                stroker=QPainterPathStroker()
                stroker.setWidth(width)
                stroker.setJoinStyle(Qt.PenJoinStyle.MiterJoin)
                stroker.setCapStyle(Qt.PenCapStyle.FlatCap)
                self.mask=self.mask.united(self.base_inverse.map(p.transform().map(stroker.createStroke(q))))

    def layer(self,a,fn,x=0,y=0,sx=1.,sy=None,angle=0.,clip=None,rect=None):
        if a<=0: return
        p=self.p; p.save()
        try:
            p.setOpacity(p.opacity()*unit(a))
            p.translate(x,y); p.rotate(angle); p.scale(sx,sx if sy is None else sy)
            if clip is not None: p.setClipPath(path(clip),Qt.ClipOperation.IntersectClip)
            if rect is not None: p.setClipRect(QRectF(*rect),Qt.ClipOperation.IntersectClip)
            fn()
        finally: p.restore()

    def chevron(self,w,h):
        d=self.draw; b=2.7 if w==29 else 2.2
        d(f"M{-w} 2.4L0 {-h+1.4}L{w} 2.4V{h+1.4}L0 .4L{-w} {h+1.4}Z","#493018")
        d(f"M{-w} 1L0 {-h}L{w} 1V{h}L0 -1L{-w} {h}Z",
          gradient(-24,-h,23,h,((0,"#fff0c7"),(.22,"#d9ab60"),(.43,"#976126"),(.59,"#f7d68f"),(.8,"#b58139"),(1,"#77501e"))),"#d7ad68",.7)
        d(f"M{-w} 1L0 {-h}L{w} 1L{w-b} {1+b}L0 {-h+b}L{-w+b} {1+b}Z","#f9e4b5")
        d(f"M{w} {h}L0 -1L{-w} {h}L{-w+b} {h-b}L0 {-1-b}L{w-b} {h-b}Z","#62401b")

    def ring(self):
        d=self.draw
        d(hexagon(46.52),None,"#54391c",5.1)
        d(hexagon(46.52),None,dense(),4.5)
        d(hexagon(48.35),None,edge(),.65)
        d(hexagon(44.48),None,"#76501f",.65)
        d(hexagon(39),None,"#dbb56a",1.1)

    def shield(self):
        d=self.draw
        d("M0 -44L31 -32L30 7Q27 26 0 44Q-27 26 -30 7L-31 -32Z",dense(),"#d9b779",1.1)
        d("M0 -41L28 -30L27 7Q24 25 0 40Q-24 25 -27 7L-28 -30Z",None,edge(),1.5)
        d("M0 -34L21 -25L21 7Q18 22 0 32Q-18 22 -21 7L-21 -25Z",armor(),"#68491f",1.9,dark=True)

    def side(self):
        d=self.draw
        d("M29 -25L45 -36L42 -17L27 -5Z",dense(),"#d2a763",.8)
        d("M29 -8L47 -16L42 2L26 13Z",dense(),"#c69b58",.8)
        d("M31 -25L43 -32L40 -23L30 -15M31 -6L43 -12L40 -5L29 3","#d6b171")
        d("M30 -14L42 -18M30 6L41 0",None,"#67441c",1.1)

    def sword(self):
        d=self.draw
        d("M0 -28L6.1 -17V11H-6.1V-17Z","#241a10","#251a0e",1.7)
        d("M0 -28L5.8 -17V11H-5.8V-17Z",dense(),"#e9ca8c",.7)
        d("M0 -28L0 10H-5.2V-17Z",edge())
        d("M0 -24V10",None,"#f1d69b",.9)
        d("M-9.5 10.5H9.5L8 15H-8Z",dense(),"#ebc989",.8)
        d("M-3.6 15H3.6V24L0 27L-3.6 24Z","#9d6e32","#d7ae6b",.7)
        d("M-2.5 17H2.5M-2.5 20H2.5",None,"#52391e",.8)

    def wing(self):
        d=self.draw
        d("M9 -11L20 -16Q36 -27 53 -39L46 -19L28 -8L48 -15L40 2L24 10L39 7L29 23L13 23Z","#593b1c","#b58a46",1.1)
        d("M9 -11L20 -16Q36 -27 53 -39L46 -20Q35 -13 17 -5Z",dense(),"#e7c68b",.9)
        d("M13 -4Q29 -13 48 -15L40 2Q30 9 15 12Z",dense(),"#d6aa66",.85)
        d("M14 13Q26 9 39 7L29 23L13 23Z",dense(),"#d3a868",.8)
        d("M21 -14L48 -35L43 -26L19 -10Z",edge())
        d("M21 -4L43 -11L37 -4L19 5Z",edge())
        d("M18 14L34 10L29 16L16 20Z",edge())
        d("M17 -5Q34 -13 46 -19M16 12Q29 6 40 2",None,"#5a3b1b",1.6)

    def bird(self):
        d=self.draw
        d("M-19 -10L-18 -23Q-17 -34 -7 -39L9 -39L18 -35L30 -32L27 -26L23 -23L22 -29L14 -28L11 -23L13 -17L21 -8L23 9L12 28L0 43L-12 28L-23 9Z",dense(),"#e3c28b",1.1)
        d("M-17 -23Q-15 -33 -7 -37L9 -37L16 -33L3 -34L-7 -28L-11 -15L-17 -10Z",edge())
        d("M-11 -15L-4 -23L3 -27L11 -23L13 -17L21 -8L7 -14L-1 -10L-10 -5Z","#90632f")
        d("M7 -33L18 -32L14 -29L9 -30Z","#322315")
        d("M18 -35L30 -32L27 -26L23 -23L22 -29L19 -30Z",edge(),"#b48a49",.7)
        d("M14 -28L11 -23L13 -17",None,"#67451e",1.15)
        d("M-17 26L-6 35L-12 45L0 39L12 45L6 35L17 26",dense(),"#cda45d",.8)

    def crest(self):
        d=self.draw
        d("M0 -15L19 -5L16 22L0 36L-16 22L-19 -5Z","#583b1b","#edcf95",1.1)
        d("M0 -14L18 -4L15 21L0 34L-15 21L-18 -4Z",dense(),"#f0d09a",1.2)
        d("M0 -8L11 -1L9 18L0 26L-9 18L-11 -1Z","#17191e","#835c2c",.8,dark=True)
        d("M0 -5L7.8 7L0 22L-7.8 7Z",edge(),"#f4d8a0",.7)
        d("M0 -5V22L7.8 7Z","#90602a")

    def flash(self,t,at,amount,rad=55):
        z=t-at
        if not 0<=z<=320: return
        from math import exp
        g=QRadialGradient(0,0,rad)
        c=QColor(239,204,138); c.setAlphaF(amount*exp(-z/75))
        g.setColorAt(0,c); g.setColorAt(1,QColor(239,204,138,0))
        self.p.fillPath(hexagon(rad),QBrush(g))

    def echo(self,t,at,ampl=.95,scale=.36,length=500):
        u=(t-at)/length
        if not 0<=u<1: return
        m=gradient(-42,-60,36,50,((0,"#9b743a22"),(.22,"#ffe5b0e6"),(.42,"#e8c08040"),(.65,"#fff0cbd1"),(1,"#a57d401f")))
        old=self.track; self.track=False
        try:
            self.layer(ampl*(1-u)**1.8,lambda:(self.draw(hexagon(46),None,m,1.9-1.3*u),
                       self.draw(hexagon(43.5),None,m,.65)),sx=1+scale*(1-(1-u)**2.7))
        finally: self.track=old

    def render(self,r,t):
        if r<2:
            if r:
                lock=680
                self.flash(t,lock,.14)
                self.echo(t,lock); self.echo(t,lock+105,.30,.27,410)
                self.layer(.9*ease((t-310)/120),lambda:self.draw(hexagon(46),"#1a1711",dark=True))
                if t<lock:
                    for j in range(2):
                        for i in range(6):
                            u=unit((t-320-j*30-(i%3)*30)/270)
                            a=(i+.5)*pi/3; d=heavy(u,13); rad=39 if j else 46
                            q=QPainterPath(); q.moveTo(*vertex(rad,i)); q.lineTo(*vertex(rad,i+1))
                            self.layer(smooth(u/.24),lambda:self.draw(q,None,"#dbb56a" if j else gold(),1.1 if j else 3.6),sin(a)*d,-cos(a)*d)
                else:
                    self.layer(1,self.ring,sx=curve(t-lock,((0,1),(35,.97),(95,1.018),(160,1))))
            for i in range(3 if r else 2):
                start=40+i*82 if r else 45+i*250
                u=unit((t-start)/(185 if r else 235))
                y=12.5-i*12.5-3 if r else 9.5-i*19
                self.layer(smooth(u/.30),lambda:self.chevron(20 if r else 29,9 if r else 14),y=y+heavy(u,13 if r else 21))
        elif r==2:
            self.flash(t,410,.12); self.flash(t,510,.12)
            u=ease((t-55)/220)
            for s in (-1,1):
                a=ease((t-150)/150)
                self.layer(a,self.side,s*10*(1-a),sx=s,sy=1)
            # At full assembly draw once, avoiding a seam and duplicate mask.
            if u>=1: self.shield()
            else:
                for s in (-1,1):
                    self.layer(u,self.shield,s*15*(1-u),rect=(-55 if s<0 else 0,-60,55,120))
            for s in (-1,1):
                b=unit((t-290-(100 if s==1 else 0))/180); v=ease(b)
                self.layer(smooth(b/.25),self.sword,s*14*(1-v),-18*(1-v),angle=s*(15+28*v))
            self.layer(ease((t-565)/110),lambda:self.draw("M0 20L9 26L0 32L-9 26Z",bright()))
        else:
            self.flash(t,955,.17)
            clips=("M0 -60H65V-21L22 -5L0 0Z","M0 0L22 -5L65 -21V0L24 11L0 17Z","M0 17L24 11L65 0V60H0Z")
            for s in (-1,1):
                def wings():
                    if t>=925: self.wing()
                    else:
                        for i,c in enumerate(clips):
                            v=ease((t-205-i*90)/540)
                            self.layer(1 if v>0 else 0,self.wing,clip=c,rect=(0,-60,65*v,120))
                self.layer(1,wings,sx=s,sy=1)
            u=ease((t-30)/250)
            self.layer(u,self.bird,sx=.86+.14*u)
            v=unit((t-820)/200)
            self.layer(smooth(v/.45),self.crest,y=-heavy(v,8),sx=1+.05*(1-ease(v)))

def paint_rank(p,kind,t):
    r=RANK_INDEX[kind]
    start=(570,775,680,1060)[r]; length=(380,430,440,560)[r]
    u=(t-start)/length
    art=Art(p,0<u<1)
    art.render(r,t)
    if not 0<u<1 or art.mask.isEmpty(): return
    x=-100+200*u
    shine=gradient(x-18,-40,x+18,40,((0,"#fff0cc00"),(.38,"#ffe6af35"),(.49,"#fff9e6cc"),(.57,"#f5d18b33"),(1,"#fff0cc00")))
    p.save()
    try:
        p.setClipPath(art.mask,Qt.ClipOperation.IntersectClip)
        p.setOpacity(p.opacity()*.68*sin(pi*u))
        p.fillRect(QRectF(-70,-70,140,140),shine)
    finally: p.restore()

def paint_banner_sheen(p,kind,t,alpha,panel):
    """One reflection across the metal trim, not the panel background."""
    u=(t-SHEEN_START[kind])/SHEEN_DURATION
    if not 0<u<1: return
    x=-48+414*u
    h=gradient(x-35,0,x+35,0,((0,"#fff2cb00"),(.25,"#e4bf7922"),(.46,"#fff2cb99"),(.52,"#fff8e2bb"),(.64,"#d5ad5733"),(1,"#fff2cb00")))
    p.save()
    try:
        p.setOpacity(alpha*.65*sin(pi*u))
        p.strokePath(panel,QPen(h,1.1))
        p.strokePath(path("M123 77H294"),QPen(h,1.05))
        p.fillRect(QRectF(313,19,2 if kind=="promoted" else 3,62),h)
    finally: p.restore()
