"""Exact synthetic 1D-track clearance; not a mesh/simulator collision query."""
from dataclasses import dataclass, replace
from fractions import Fraction as Q
from itertools import product
import json
import sys
import unittest

VERSION = "paper-step-clearance-v1"
FRAME = "course-forward-up-v1"
FLOOR = "paper-platform-v1"
RADIUS = 1
SOLE = 1

@dataclass(frozen=True)
class Knot:
    t_ms: int
    x_mm: int
    z_mm: int
    frame: str = FRAME
    version: str = VERSION

@dataclass(frozen=True)
class Block:
    lo: int = 5
    hi: int = 6
    top: int = 5
    world: str = FLOOR

def check_block(w):
    if (w.world != FLOOR or any(type(a) is not int for a in (w.lo,w.hi,w.top))
            or w.lo>w.hi):
        raise ValueError("obstacle")
def check_knot(k,slot):
    if (k.frame,k.version)!=(FRAME,VERSION):
        raise ValueError("frame")
    if any(type(a) is not int for a in (k.t_ms,k.x_mm,k.z_mm)) or k.t_ms != 10*slot:
        raise ValueError("knot")

def segment(a,b,w):
    xmin,xmax=w.lo-RADIUS,w.hi+RADIUS
    dx=b.x_mm-a.x_mm
    if dx==0:
        if not xmin<=a.x_mm<=xmax:
            return None
        left,right=Q(0),Q(1)
    else:
        r,s=sorted((Q(xmin-a.x_mm,dx),Q(xmax-a.x_mm,dx)))
        left,right=max(Q(0),r),min(Q(1),s)
        if left>right:
            return None
    dz=b.z_mm-a.z_mm
    u=left if dz>=0 else right
    c=a.z_mm+u*dz-SOLE-w.top
    t=a.t_ms+u*(b.t_ms-a.t_ms)
    return c,t

def evaluate(knots,w=Block()):
    check_block(w)
    if len(knots)<2:
        raise ValueError("plan")
    gaps=[]
    for i,k in enumerate(knots):
        if k is None:
            gaps.append(i)
        else:
            check_knot(k,i)
    hits=[]
    for a,b in zip(knots,knots[1:]):
        if a is not None and b is not None:
            r=segment(a,b,w)
            if r is not None:
                hits.append(r)
    witness=min(hits) if hits else None
    status=("touch_or_overlap" if witness is not None and witness[0]<=0 else
            "unknown_missing" if gaps else
            "clear" if witness is not None else "no_horizontal_overlap")
    peak=max((k.z_mm for k in knots if k is not None),default=None)
    return dict(status=status,gaps=gaps,observed_peak_center_mm=peak,
                min_known_clearance_mm=str(witness[0]) if witness else None,
                witness_ms=str(witness[1]) if witness else None)

SAFE=(Knot(0,0,3),Knot(10,5,9),Knot(20,10,3))
CLIP=(Knot(0,0,3),Knot(10,1,9),Knot(20,10,3))

def report():
    return dict(version=VERSION,frame=FRAME,units={"position":"mm","time":"ms"},
                obstacle=[5,6,5],radius_mm=RADIUS,sole_offset_mm=SOLE,
                safe=evaluate(SAFE),clip=evaluate(CLIP),
                missing=evaluate((SAFE[0],None,SAFE[2])))

class Verify(unittest.TestCase):
    def test_same_peak_not_same_clearance(self):
        r=report()
        self.assertEqual(r["safe"]["observed_peak_center_mm"],
                         r["clip"]["observed_peak_center_mm"])
        self.assertEqual(r["safe"]["min_known_clearance_mm"],"3/5")
        self.assertEqual(r["safe"]["status"],"clear")
        self.assertEqual(r["clip"]["min_known_clearance_mm"],"-1")
        self.assertEqual(r["clip"]["status"],"touch_or_overlap")
        self.assertEqual((r["safe"]["witness_ms"],r["clip"]["witness_ms"]),("14","50/3"))

    def test_constant_height_interval_oracle(self):
        cells=0
        for a,b,z in product(range(11),range(11),range(4,9)):
            out=evaluate((Knot(0,a,z),Knot(10,b,z)))
            overlap=(min(a,b)<=7 and max(a,b)>=4)
            expected=None if not overlap else str(z-6)
            self.assertEqual(out["min_known_clearance_mm"],expected)
            self.assertEqual(out["status"],"no_horizontal_overlap" if not overlap else
                                            "touch_or_overlap" if z<=6 else "clear")
            cells+=1
        self.assertEqual(cells,605)

    def test_endpoints_clear_but_sweep_fails(self):
        a,b=Knot(0,0,5),Knot(10,10,5)
        self.assertEqual(evaluate((a,b))["status"],"touch_or_overlap")
        self.assertEqual(evaluate((a,b))["witness_ms"],"4")

    def test_boundaries(self):
        self.assertEqual(evaluate((Knot(0,4,6),Knot(10,0,6)))["status"],"touch_or_overlap")
        self.assertEqual(evaluate((Knot(0,4,7),Knot(10,4,8)))["min_known_clearance_mm"],"1")
        self.assertEqual(evaluate((Knot(0,3,4),Knot(10,3,3)))["status"],"no_horizontal_overlap")

    def test_gap_is_not_clear(self):
        self.assertEqual(report()["missing"]["status"],"unknown_missing")
        out=evaluate((Knot(0,4,5),Knot(10,6,5),None))
        self.assertEqual(out["status"],"touch_or_overlap")
        self.assertEqual(out["gaps"],[2])

    def test_reject_mismatched_world_or_knot(self):
        for bad in (replace(SAFE[1],frame="body"),replace(SAFE[1],version="future"),
                    replace(SAFE[1],z_mm=True),replace(SAFE[1],t_ms=9)):
            with self.assertRaises(ValueError):
                evaluate((SAFE[0],bad,SAFE[2]))
        for bad in (Block(world="alike"),Block(lo=6,hi=5)):
            with self.assertRaises(ValueError):
                evaluate(SAFE,bad)

if __name__=="__main__":
    if sys.argv[1:]==["report"]:
        print(json.dumps(report(),sort_keys=True))
    else:
        unittest.main(verbosity=2)
