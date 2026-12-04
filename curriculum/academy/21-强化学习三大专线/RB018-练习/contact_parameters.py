from dataclasses import dataclass, replace
from fractions import Fraction as F
from itertools import product
import sys
import unittest

@dataclass(frozen=True)
class Record:
    tick: int
    gap: int
    approach: int | None
    normal: int | None
    version: str = "contact-paper-v1"
    epoch: int = 4
    pair: str = "face-A:plane-B"
    clock: str = "virtual-ms"
    units: tuple = ("mm","mm/s","mN")
    origin: str = "independent-paper"

BASE = (Record(0,2,3,0), Record(5,1,3,0), Record(10,0,2,0),
        Record(15,-2,0,4), Record(20,-2,2,6), Record(25,-1,-2,0))
CANDIDATES = ((1,1),(1,2),(2,1),(2,2),(3,1),(3,2))

def geometry(g, margin=1):
    return ("OUTSIDE" if g>margin else "NEAR" if g>0
            else "TOUCH" if g==0 else "OVERLAP")

def law(g, v, k, c):
    if g>=0:
        return 0
    if v is None:
        return None
    return max(0,k*(-g)+c*v)

def audit(rows):
    if (not rows or any(r.version!="contact-paper-v1" or r.epoch!=4
            or type(r.epoch) is not int or r.pair!="face-A:plane-B"
            or r.clock!="virtual-ms" or r.units!=("mm","mm/s","mN")
            or r.origin!="independent-paper" or type(r.gap) is not int
            or type(r.tick) is not int or r.tick<0
            or (r.approach is not None and type(r.approach) is not int)
            or (r.normal is not None and (type(r.normal) is not int or r.normal<0))
            for r in rows)
            or any(a.tick>=b.tick for a,b in zip(rows,rows[1:]))):
        return "INVALID", (), 0, ()
    stages = tuple(geometry(r.gap) for r in rows)
    known = tuple(r for r in rows if r.normal is not None and
                  (r.gap>=0 or r.approach is not None))
    matches = tuple((k,c) for k,c in CANDIDATES if
                    all(law(r.gap,r.approach,k,c)==r.normal for r in known))
    tag = ("NO_MATCH" if not matches else "AMBIGUOUS" if len(matches)>1
           else "PARTIAL_UNIQUE" if len(known)<len(rows) else "UNIQUE_IN_SET")
    return tag,matches,len(known),stages

class Checks(unittest.TestCase):
    def test_geometry(self):
        self.assertEqual([geometry(x) for x in (2,1,0,-1)],
                         ["OUTSIDE","NEAR","TOUCH","OVERLAP"])
        self.assertEqual([law(x,5,2,1) for x in (2,1,0)], [0,0,0])

    def test_same_gap(self):
        self.assertEqual([law(-2,v,2,1) for v in (0,2,-2,-6)], [4,6,2,0])
        self.assertEqual(audit(BASE),("UNIQUE_IN_SET",((2,1),),6,
                                     ("OUTSIDE","NEAR","TOUCH","OVERLAP","OVERLAP","OVERLAP")))

    def test_identifiability(self):
        # Pinned nonzero-approach witness and unload observation both held out.
        self.assertEqual(audit(BASE[:4])[:3],("AMBIGUOUS",((2,1),(2,2)),4))
        missing = BASE[:4]+(replace(BASE[4],approach=None),)
        self.assertEqual(audit(missing)[:3],("AMBIGUOUS",((2,1),(2,2)),4))
        self.assertEqual(audit(BASE[:-1]+(replace(BASE[-1],normal=None),))[:3],
                         ("PARTIAL_UNIQUE",((2,1),),5))

    def test_falsifier(self):
        self.assertEqual(audit(BASE[:2]+(replace(BASE[2],normal=1),)+BASE[3:])[0],"NO_MATCH")
        self.assertEqual(audit(BASE[:-1]+(replace(BASE[-1],normal=1),))[0],"NO_MATCH")
        self.assertEqual(law(-1,-2,2,1),0)

    def test_identity(self):
        for kw in (dict(origin="echo"),dict(units=("m","mm/s","mN")),
                   dict(version="old"),dict(epoch=3),dict(pair="other"),
                   dict(clock="wall"),dict(normal=True),dict(tick=0)):
            self.assertEqual(audit(BASE[:1]+(replace(BASE[1],**kw),)+BASE[2:])[0],"INVALID")

    def test_grid(self):
        count=0
        for k,c,g,v in product(range(1,8),range(1,6),range(-4,5),range(-5,6)):
            raw=-k*g+c*v
            expected=raw if g<0 and raw>0 else 0
            self.assertEqual(law(g,v,k,c),expected)
            if g<0 and raw>0 and v!=0:
                rest=law(g,0,k,c)
                self.assertEqual(F(expected-rest,v),c)
            count+=1
        self.assertEqual(count,3465)

def report():
    print("contact-paper-v1; mm; mm/s; mN; epoch=4; clock=virtual-ms; hardware=UNVERIFIED")
    for label, rows in (
        ("baseline",BASE),("static-only",BASE[:4]),
        ("moving-point-missing",BASE[:4]+(replace(BASE[4],approach=None),)),
        ("last-value-missing",BASE[:-1]+(replace(BASE[-1],normal=None),)),
        ("touch-force-conflict",BASE[:2]+(replace(BASE[2],normal=1),)+BASE[3:]),
        ("echo",BASE[:1]+(replace(BASE[1],origin="echo"),)+BASE[2:]),
    ):
        print(label,audit(rows))
    print("samples(gap,approach,observed,model)",tuple((r.gap,r.approach,r.normal,
          law(r.gap,r.approach,2,1)) for r in BASE))
    print("grid=3465; same-gap=-2 with approach (0,2,-2,-6) -> (4,6,2,0)")

if __name__=="__main__":
    if sys.argv[1:]==["report"]:
        report()
    else:
        unittest.main()
