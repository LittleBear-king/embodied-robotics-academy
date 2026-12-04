"""Exact offline 1D-profile and fixed-foot envelope exercise, not physics."""
from dataclasses import dataclass, replace
from fractions import Fraction as Q
from itertools import product
import json
import sys
import unittest

VERSION="paper-terrain-profiles-v1"
FRAME="paper-forward-up"
SOLE=1
HALF=1

@dataclass(frozen=True)
class Terrain:
    kind: str
    rise_mm: int=6
    run_mm: int=8
    frame: str=FRAME
    version: str=VERSION

@dataclass(frozen=True)
class Knot:
    t_ms: int
    x_mm: int
    center_mm: int
    frame: str=FRAME
    version: str=VERSION

def validate(g):
    if (g.frame,g.version)!=(FRAME,VERSION) or g.kind not in ("ramp","step"):
        raise ValueError("terrain-identity")
    if any(type(v) is not int for v in (g.rise_mm,g.run_mm)) or min(g.rise_mm,g.run_mm)<=0:
        raise ValueError("terrain-size")

def height(g,x):
    if g.kind=="step":
        return Q(g.rise_mm if 2*x>=g.run_mm else 0)
    return Q(g.rise_mm)*max(Q(0),min(Q(1),Q(x)/g.run_mm))

def witness(g,a,b):
    dx=b.x_mm-a.x_mm
    slots={Q(0),Q(1)}
    changes=(Q(0),Q(g.run_mm)) if g.kind=="ramp" else (Q(g.run_mm,2),)
    if dx:
        for z in changes:
            u=(z-a.x_mm-HALF)/dx
            if 0<=u<=1:
                slots.add(u)
    result=[]
    for u in slots:
        x=a.x_mm+dx*u
        z=a.center_mm+(b.center_mm-a.center_mm)*u
        result.append((z-SOLE-height(g,x+HALF),a.t_ms+(b.t_ms-a.t_ms)*u,x))
    return min(result)

def evaluate(g,knots):
    validate(g)
    if len(knots)<2:
        raise ValueError("trajectory")
    gaps=[]
    for j,p in enumerate(knots):
        if p is None:
            gaps.append(j)
            continue
        if (p.frame,p.version)!=(FRAME,VERSION):
            raise ValueError("trajectory-identity")
        if any(type(v) is not int for v in (p.t_ms,p.x_mm,p.center_mm)) or p.t_ms!=10*j:
            raise ValueError("trajectory-grid")
    cand=[witness(g,a,b) for a,b in zip(knots,knots[1:]) if a is not None and b is not None]
    w=min(cand) if cand else None
    status="touch_or_overlap" if w and w[0]<=0 else "unknown_missing" if gaps else "clear"
    return dict(profile=g.kind,min_known_mm=str(w[0]) if w else None,
                witness_ms=str(w[1]) if w else None,witness_x_mm=str(w[2]) if w else None,
                state=status,gaps=gaps)

PATH=(Knot(0,0,2),Knot(10,4,6),Knot(20,8,9))

def report():
    return dict(version=VERSION,frame=FRAME,endpoints_mm=[[0,0],[8,6]],
                sole_mm=SOLE,half_foot_mm=HALF,
                ramp=evaluate(Terrain("ramp"),PATH),
                step=evaluate(Terrain("step"),PATH),
                missing=evaluate(Terrain("step"),(PATH[0],None,PATH[-1])))

class Verify(unittest.TestCase):
    def test_equal_endpoints_not_equal_clearance(self):
        d=report()
        self.assertEqual((d["ramp"]["min_known_mm"],d["ramp"]["state"]),("1/4","clear"))
        self.assertEqual((d["step"]["min_known_mm"],d["step"]["state"]),("-2","touch_or_overlap"))
        self.assertEqual((d["step"]["witness_x_mm"],d["step"]["witness_ms"]),("3","15/2"))

    def test_constant_height_oracle(self):
        n=0
        for kind,x0,x1,z in product(("ramp","step"),range(-2,11),range(-2,11),range(4,9)):
            out=evaluate(Terrain(kind),(Knot(0,x0,z),Knot(10,x1,z)))
            high=max(x0,x1)+1
            ref=Q(6 if high>=4 else 0) if kind=="step" else Q(3*min(8,max(0,high)),4)
            self.assertEqual(out["min_known_mm"],str(z-1-ref))
            n+=1
        self.assertEqual(n,1690)

    def test_edge_and_reverse(self):
        rows=(Knot(0,0,5),Knot(10,8,9))
        flip=(Knot(0,8,9),Knot(10,0,5))
        a=evaluate(Terrain("step"),rows)
        b=evaluate(Terrain("step"),flip)
        self.assertEqual((a["min_known_mm"],b["min_known_mm"]),("-1/2","-1/2"))
        self.assertEqual((a["witness_ms"],b["witness_ms"]),("15/4","25/4"))

    def test_outsole_not_center(self):
        q=(Knot(0,2,7),Knot(10,3,7))
        a=evaluate(Terrain("step"),q)
        self.assertEqual(a["state"],"touch_or_overlap")
        self.assertEqual(a["witness_x_mm"],"3")

    def test_missing_not_clear(self):
        self.assertEqual(report()["missing"]["state"],"unknown_missing")
        bad=evaluate(Terrain("step"),PATH+(None,))
        self.assertEqual(bad["state"],"touch_or_overlap")
        self.assertEqual(bad["gaps"],[3])

    def test_identity_and_scale(self):
        for s in (Terrain("other"),Terrain("step",run_mm=0),
                  Terrain("step",frame="body"),Terrain("ramp",rise_mm=True)):
            with self.assertRaises(ValueError):
                evaluate(s,PATH)
        for p in (replace(PATH[1],t_ms=12),replace(PATH[1],frame="raw")):
            with self.assertRaises(ValueError):
                evaluate(Terrain("ramp"),(PATH[0],p,PATH[2]))

if __name__=="__main__":
    if sys.argv[1:]==["report"]:
        print(json.dumps(report(),sort_keys=True))
    else:
        unittest.main(verbosity=2)
