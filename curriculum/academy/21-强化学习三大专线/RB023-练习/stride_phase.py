from dataclasses import dataclass, replace
from fractions import Fraction as F
from itertools import product
import sys
import unittest

PLAN = (("L",0),("R",0),("L",1))
@dataclass(frozen=True)
class Touch:
    leg: str
    index: int
    tick: int
    x: int
    version: str = "gait-paper-v1"
    epoch: int = 3
    frame: str = "ground-forward"
    units: tuple = ("ms","mm")
    source: str = "paper-touch"

BASE=(Touch("L",0,0,0),Touch("R",0,5,4),Touch("L",1,10,8))

def evaluate(rows):
    d={}
    for r in rows:
        k=(r.leg,r.index)
        if (k not in PLAN or k in d or type(r.index) is not int
                or type(r.tick) is not int or r.tick<0 or type(r.x) is not int
                or r.version!="gait-paper-v1" or type(r.epoch) is not int or r.epoch!=3
                or r.frame!="ground-forward" or r.units!=("ms","mm")
                or r.source!="paper-touch"):
            return ("INVALID",None,None,None,None)
        d[k]=r
    ordered=tuple(d[k] for k in PLAN if k in d)
    if any(a.tick>=b.tick for a,b in zip(ordered,ordered[1:])):
        return ("ORDER_CONFLICT",None,None,None,None)
    a,b,c=(d.get(k) for k in PLAN)
    stride=None if a is None or c is None else c.x-a.x
    period=None if a is None or c is None else c.tick-a.tick
    steps=(None if a is None or b is None else b.x-a.x,
           None if b is None or c is None else c.x-b.x)
    phase=None if any(r is None for r in (a,b,c)) else F(b.tick-a.tick,period)
    return ("COMPLETE" if len(d)==3 else "PARTIAL",stride,period,steps,phase)

def circular_error(a,b):
    if not (0<=a<1 and 0<=b<1):
        raise ValueError("phase must be in [0,1)")
    delta=abs(a-b)
    return min(delta,1-delta)

class Checks(unittest.TestCase):
    def test_independent_metrics(self):
        self.assertEqual(evaluate(BASE),("COMPLETE",8,10,(4,4),F(1,2)))
        self.assertEqual(evaluate((BASE[0],replace(BASE[1],tick=2),BASE[2])),
                         ("COMPLETE",8,10,(4,4),F(1,5)))
        self.assertEqual(evaluate((BASE[0],replace(BASE[1],x=3),replace(BASE[2],x=6))),
                         ("COMPLETE",6,10,(3,3),F(1,2)))

    def test_direction_and_asymmetry(self):
        self.assertEqual(evaluate((BASE[0],replace(BASE[1],x=7),BASE[2]))[3],(7,1))
        flipped=tuple(replace(r,x=-r.x) for r in BASE)
        self.assertEqual(evaluate(flipped),("COMPLETE",-8,10,(-4,-4),F(1,2)))

    def test_partial(self):
        self.assertEqual(evaluate((BASE[0],BASE[2])),("PARTIAL",8,10,(None,None),None))
        self.assertEqual(evaluate(BASE[:2]),("PARTIAL",None,None,(4,None),None))
        self.assertEqual(evaluate(()),("PARTIAL",None,None,(None,None),None))

    def test_identity(self):
        for kw in (dict(source="command"),dict(units=("s","m")),dict(epoch=2),
                   dict(version="old"),dict(frame="body"),dict(index=True),dict(x=False)):
            self.assertEqual(evaluate((BASE[0],replace(BASE[1],**kw),BASE[2]))[0],"INVALID")
        self.assertEqual(evaluate(BASE+BASE[:1])[0],"INVALID")
        self.assertEqual(evaluate((BASE[0],replace(BASE[1],tick=10),BASE[2]))[0],"ORDER_CONFLICT")

    def test_circle(self):
        self.assertEqual(circular_error(F(99,100),F(1,100)),F(1,50))
        self.assertEqual(circular_error(F(0),F(1,2)),F(1,2))
        with self.assertRaises(ValueError):
            circular_error(F(1),F(0))

    def test_grid(self):
        count=0
        for dt1,dt2,s1,s2 in product(range(1,6),range(1,6),range(-3,4),range(-3,4)):
            rows=(Touch("L",0,3,8),Touch("R",0,3+dt1,8+s1),
                  Touch("L",1,3+dt1+dt2,8+s1+s2))
            tag,stride,period,steps,phase=evaluate(rows[::-1])
            self.assertEqual((tag,stride,period,steps),("COMPLETE",s1+s2,dt1+dt2,(s1,s2)))
            self.assertEqual(phase*period,dt1)
            count+=1
        self.assertEqual(count,1225)

def report():
    print("gait-paper-v1; ground-forward; mm/ms; epoch=3; physical=UNVERIFIED")
    for name,rows in (
        ("base",BASE),("same-stride-new-phase",(BASE[0],replace(BASE[1],tick=2),BASE[2])),
        ("same-phase-new-stride",(BASE[0],replace(BASE[1],x=3),replace(BASE[2],x=6))),
        ("same-stride-asymmetric",(BASE[0],replace(BASE[1],x=7),BASE[2])),
        ("mid-missing",(BASE[0],BASE[2])),("cycle-end-missing",BASE[:2]),
        ("tie",(BASE[0],replace(BASE[1],tick=10),BASE[2])),
    ):
        print(name,evaluate(rows))
    print("circular-99-1",circular_error(F(99,100),F(1,100)))
    print("grid=1225; phase=touchdown-event phase, not stance duty or swing duration")

if __name__=="__main__":
    if sys.argv[1:]==["report"]:
        report()
    else:
        unittest.main()
