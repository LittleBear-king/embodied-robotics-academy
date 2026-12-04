"""Synthetic differential-turn analogue. No walker, simulator or device I/O."""
from dataclasses import dataclass, replace
from fractions import Fraction as Q
from itertools import product
import json
import sys
import unittest

VERSION="paper-turn-v1"
TRACK=4

@dataclass(frozen=True)
class Command:
    left_mm: int
    right_mm: int
    cap_left_mm: int
    cap_right_mm: int
    track_mm: int=TRACK
    version: str=VERSION

def bounded(c,mode):
    if c.version!=VERSION or mode not in ("clip","scale"):
        raise ValueError("contract")
    if any(type(x) is not int for x in (c.left_mm,c.right_mm,c.cap_left_mm,
                                        c.cap_right_mm,c.track_mm)):
        raise ValueError("integer")
    if c.track_mm<=0 or min(c.cap_left_mm,c.cap_right_mm)<0:
        raise ValueError("geometry")
    l,r=c.left_mm,c.right_mm
    a,b=c.cap_left_mm,c.cap_right_mm
    if mode=="clip":
        return Q(max(-a,min(l,a))),Q(max(-b,min(r,b)))
    s=min([Q(1)]+[Q(m,abs(x)) for x,m in ((l,a),(r,b)) if x!=0])
    return l*s,r*s

def geometry(l,r,w):
    s=(l+r)/2
    yaw=(r-l)/w
    return s,yaw,None if s==0 else yaw/s

def turn(c,mode):
    l,r=bounded(c,mode)
    s,y,k=geometry(l,r,c.track_mm)
    return dict(left_mm=str(l),right_mm=str(r),signed_center_arc_mm=str(s),
                yaw_rad=str(y),signed_curvature_rad_per_mm=None if k is None else str(k))

def shortest_deg(target,current):
    if type(target) is not int or type(current) is not int:
        raise ValueError("angle")
    return ((target-current+180)%360)-180

def mirror(c):
    return replace(c,left_mm=c.right_mm,right_mm=c.left_mm,
                   cap_left_mm=c.cap_right_mm,cap_right_mm=c.cap_left_mm)

DEMO=Command(2,6,4,4)
ASYM=Command(2,6,3,5)

def report():
    return dict(contract=VERSION,requested=turn(replace(DEMO,cap_right_mm=6),"clip"),
                clip=turn(DEMO,"clip"),scale=turn(DEMO,"scale"),
                spin=turn(Command(-2,2,4,4),"scale"),
                asym_same_device_swap=turn(replace(ASYM,left_mm=6,right_mm=2),"clip"),
                asym_mirror_device=turn(mirror(ASYM),"clip"),
                shortest_deg={"179_to_-179":shortest_deg(-179,179),
                              "-179_to_179":shortest_deg(179,-179),
                              "half_turn_tie":shortest_deg(180,0)})

class Verify(unittest.TestCase):
    def test_fixed(self):
        d=report()
        self.assertEqual(d["requested"]["signed_curvature_rad_per_mm"],"1/4")
        self.assertEqual(d["clip"],dict(left_mm="2",right_mm="4",signed_center_arc_mm="3",
                                       yaw_rad="1/2",signed_curvature_rad_per_mm="1/6"))
        self.assertEqual(d["scale"],dict(left_mm="4/3",right_mm="4",signed_center_arc_mm="8/3",
                                        yaw_rad="2/3",signed_curvature_rad_per_mm="1/4"))
        self.assertIsNone(d["spin"]["signed_curvature_rad_per_mm"])

    def test_scale_box_and_ratio(self):
        n=0
        for l,r,a,b in product(range(-3,4),range(-3,4),range(1,4),range(1,4)):
            c=Command(l,r,a,b)
            x,y=bounded(c,"scale")
            self.assertTrue(-a<=x<=a and -b<=y<=b)
            self.assertEqual(x*r,y*l)
            self.assertTrue(abs(x)<=abs(l) and abs(y)<=abs(r))
            if (x,y)!=(l,r):
                self.assertTrue(abs(x)==a or abs(y)==b)
            for mode in ("clip","scale"):
                self.assertEqual(bounded(mirror(c),mode),bounded(c,mode)[::-1])
            n+=1
        self.assertEqual(n,441)

    def test_joint_limits_cannot_be_ignored_when_mirroring(self):
        a,b=bounded(ASYM,"clip")
        self.assertEqual((a,b),(2,5))
        self.assertEqual(bounded(mirror(ASYM),"clip"),(5,2))
        self.assertEqual(bounded(replace(ASYM,left_mm=6,right_mm=2),"clip"),(3,2))

    def test_pause_and_spin_do_not_fake_curvature(self):
        self.assertEqual(turn(Command(-2,2,4,4),"scale")["yaw_rad"],"1")
        self.assertEqual(turn(Command(2,6,0,4),"scale")["yaw_rad"],"0")
        self.assertIsNone(turn(Command(2,6,0,4),"scale")["signed_curvature_rad_per_mm"])

    def test_wrap(self):
        self.assertEqual(shortest_deg(-179,179),2)
        self.assertEqual(shortest_deg(179,-179),-2)
        self.assertEqual(shortest_deg(180,0),-180)
        for a,b in product(range(-360,361,15),range(-180,181,15)):
            y=shortest_deg(a,b)
            self.assertTrue(-180<=y<180)
            self.assertEqual((a-b-y)%360,0)
            self.assertEqual(abs(y),min(abs((a-b)+360*k) for k in range(-5,6)))

    def test_reject(self):
        for c in (replace(DEMO,version="fresh"),replace(DEMO,track_mm=0),
                  replace(DEMO,cap_left_mm=-1),replace(DEMO,left_mm=True)):
            with self.assertRaises(ValueError):
                bounded(c,"scale")
        with self.assertRaises(ValueError):
            shortest_deg(True,0)

if __name__=="__main__":
    if sys.argv[1:]==["report"]:
        print(json.dumps(report(),sort_keys=True))
    else:
        unittest.main(verbosity=2)
