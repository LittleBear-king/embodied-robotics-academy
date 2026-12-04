from dataclasses import dataclass, replace
from fractions import Fraction as F
from itertools import product
import sys
import unittest

@dataclass(frozen=True)
class Sample:
    tick: int
    ref: int
    observed: int | None
    generation: int = 1
    version: str = "pd-paper-v1"
    units: tuple = ("ms", "mrad", "mN*m")
    frame: str = "paper-axis"
    source: str = "independent-paper"

def run(rows, mode="MEASUREMENT"):
    if mode not in ("MEASUREMENT","ERROR"):
        return "INVALID",()
    prev=None
    last=None
    out=[]
    for r in rows:
        if (type(r.tick) is not int or r.tick<0 or last is not None and r.tick<=last
                or type(r.ref) is not int
                or r.observed is not None and type(r.observed) is not int
                or type(r.generation) is not int or r.generation!=1
                or r.version!="pd-paper-v1" or r.units!=("ms","mrad","mN*m")
                or r.frame!="paper-axis" or r.source!="independent-paper"):
            return "INVALID",()
        last=r.tick
        if r.observed is None:
            out.append((r.tick,"UNKNOWN",None,None,None,None))
            prev=None
            continue
        p=2*(r.ref-r.observed)
        if prev is None:
            out.append((r.tick,"PROPORTIONAL_ONLY",p,None,p,max(-8,min(8,p))))
        else:
            dt=r.tick-prev.tick
            diff=prev.observed-r.observed
            if mode=="ERROR":
                diff+=r.ref-prev.ref
            d=F(4*diff,dt)
            raw=p+d
            out.append((r.tick,"PD",p,d,raw,max(-8,min(8,raw))))
        prev=r
    return "VALID",tuple(out)

BASE=(Sample(0,0,0),Sample(2,3,0),Sample(4,3,1),Sample(8,3,2))

class Checks(unittest.TestCase):
    def test_step(self):
        a=run(BASE)[1][1]
        b=run(BASE,"ERROR")[1][1]
        self.assertEqual(a,(2,"PD",6,0,6,6))
        self.assertEqual(b,(2,"PD",6,6,12,8))
        self.assertEqual(run(BASE)[1][2:],run(BASE,"ERROR")[1][2:])

    def test_intervals(self):
        self.assertEqual(run(BASE)[1][-2:],((4,"PD",4,-2,2,2),(8,"PD",2,-1,1,1)))
        self.assertEqual(run((Sample(0,0,4),Sample(10,0,4)))[1][-1][-1],-8)

    def test_missing(self):
        rows=BASE[:2]+(replace(BASE[2],observed=None),BASE[3])
        self.assertEqual(run(rows)[1][2:],((4,"UNKNOWN",None,None,None,None),
                                          (8,"PROPORTIONAL_ONLY",2,None,2,2)))

    def test_same_clipped(self):
        a=(Sample(0,0,0),Sample(2,8,0))
        self.assertEqual(run(a)[1][-1][-2:],(16,8))
        self.assertEqual(run(a,"ERROR")[1][-1][-2:], (32,8))

    def test_contract(self):
        for k in (dict(source="echo"),dict(version="old"),dict(generation=2),
                  dict(frame="other"),dict(units=("s","rad","N*m")),
                  dict(tick=0),dict(observed=True)):
            self.assertEqual(run(BASE[:1]+(replace(BASE[1],**k),))[0],"INVALID")

    def test_grid(self):
        count=0
        for r0,r1,q0,q1,dt in product(range(-2,3),range(-2,3),range(-2,3),range(-2,3),range(1,5)):
            rows=(Sample(0,r0,q0),Sample(dt,r1,q1))
            slopes={"ERROR":F(r1-q1-r0+q0,dt),"MEASUREMENT":F(q0-q1,dt)}
            for mode,s in slopes.items():
                raw=2*r1-2*q1+4*s
                self.assertEqual(run(rows,mode)[1][-1][3:],(4*s,raw,sorted((-8,raw,8))[1]))
                count+=1
        self.assertEqual(count,5000)

def report():
    print("pd-paper-v1; ms/mrad/mN*m; physical=UNVERIFIED")
    for mode in ("MEASUREMENT","ERROR"):
        print(mode,*run(BASE,mode))
    print("gap",*run(BASE[:2]+(replace(BASE[2],observed=None),BASE[3])))
    print("grid=5000; columns=tick,status,P,D,raw,adopted; not closed-loop")

if __name__=="__main__":
    if sys.argv[1:]==["report"]:
        report()
    else:
        unittest.main()
