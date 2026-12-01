"""Translation-only 2D point ICP: exact rational synthetic data."""
import sys
import unittest
from fractions import Fraction as F
from dataclasses import dataclass

SCAN = ((0,0),(1,0),(0,2),(2,1))
DUPLICATE = ((8,0),(9,0),(8,2),(F(81,8),1))
MAP = SCAN + DUPLICATE
TRUE = (F(0), F(0))
HELD = (F(0), F(4))


@dataclass(frozen=True)
class Step:
    shift: tuple
    match: tuple
    before: F
    frozen: F
    after: F


def pairs(scan, target, shift):
    if not scan or not target:
        raise ValueError("empty virtual geometry")
    matched = []
    errors = []
    for x,y in scan:
        best,i=min(((x+shift[0]-a)**2+(y+shift[1]-b)**2,i)
                   for i,(a,b) in enumerate(target))
        matched.append(i)
        errors.append(best)
    return tuple(matched), F(sum(errors),len(scan))


def update(scan, target, matched):
    return tuple(F(sum(target[j][k]-p[k]
                       for p,j in zip(scan,matched,strict=True)),len(scan))
                 for k in (0,1))


def icp(scan,target,start,budget=12):
    shift=tuple(map(F,start))
    trace=[]
    for _ in range(budget):
        matched,before=pairs(scan,target,shift)
        nxt=update(scan,target,matched)
        frozen=F(sum(sum((v+nxt[k]-target[j][k])**2 for k,v in enumerate(p))
                     for p,j in zip(scan,matched,strict=True)),len(scan))
        _,after=pairs(scan,target,nxt)
        trace.append(Step(nxt,matched,before,frozen,after))
        if nxt==shift:
            return nxt,trace,"stationary"
        shift=nxt
    return shift,trace,"budget"


class Tests(unittest.TestCase):
    def test_correct_translation_fixture(self):
        shift,trace,state=icp(SCAN,MAP,(F(1,4), F(1,4)))
        self.assertEqual((shift,state),(TRUE,"stationary"))
        self.assertEqual((trace[0].before,trace[-1].after),(F(1,8),0))

    def test_wrong_basin(self):
        shift,trace,state=icp(SCAN,MAP,(8,0))
        self.assertEqual((shift,state),((F(257,32), 0),"stationary"))
        self.assertEqual(trace[-1].match,(4,5,6,7))
        self.assertEqual(trace[-1].after,F(3,1024))
        self.assertGreater(abs(HELD[0]+shift[0]-HELD[0]),8)

    def test_monotonic_but_wrong(self):
        for initial in ((1,1),(8,0),(4,0)):
            _,trace,_=icp(SCAN,MAP,initial)
            for s in trace:
                self.assertLessEqual(s.after,s.frozen)
                self.assertLessEqual(s.frozen,s.before)
            for a,b in zip(trace,trace[1:]):
                self.assertEqual(a.after,b.before)

    def test_tie_and_duplicates(self):
        self.assertEqual(pairs(((0,0),),((-1,0),(1,0)),(0,0))[0],(0,))
        self.assertEqual(pairs(((0,0),(1,0)),((0,0),),(0,0))[0],(0,0))

    def test_empty(self):
        with self.assertRaises(ValueError):
            icp(SCAN,(),(0,0))


if __name__=="__main__":
    if sys.argv[1:]==["--test"]:
        unittest.main(argv=[sys.argv[0]],verbosity=2)
    elif not sys.argv[1:]:
        for start in ((F(1,4), F(1,4)),(8,0),(4,0)):
            shift,trace,status=icp(SCAN,MAP,start)
            print("initial",start,"final",shift,status)
            for s in trace:
                print("  assignment",s.match,"mse",s.before,s.frozen,s.after)
    else:
        raise SystemExit("usage: point_align.py [--test]")
