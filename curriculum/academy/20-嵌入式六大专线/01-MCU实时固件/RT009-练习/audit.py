from dataclasses import dataclass, replace
from fractions import Fraction as F
import unittest


@dataclass(frozen=True)
class Run:
    pair: str
    arm: str
    identity: tuple               # path, task, environment, reference clock
    start: int
    end: int | None
    direct_spans: tuple | None    # scope: observed on-path CPU intervals


def audit(left, right):
    if left.pair != right.pair or not left.pair or (left.arm,right.arm)!=("base","probe"):
        raise ValueError("invalid pair identity")
    if (len(left.identity)!=4 or not all(left.identity)
            or left.identity!=right.identity):
        return "incomparable", None
    if left.end is None or right.end is None or right.direct_spans is None:
        return "unknown", None
    if min(left.end-left.start,right.end-right.start)<0:
        raise ValueError("reversed duration")
    seen_end=right.start
    direct=0
    for a,b in right.direct_spans:
        if not seen_end<=a<b<=right.end:
            raise ValueError("invalid or overlapping direct intervals")
        direct+=b-a
        seen_end=b
    lb=left.end-left.start
    rp=right.end-right.start
    return "paired", (lb,rp,rp-lb,direct,rp-lb-direct)


def tail(pairs, rank):
    r=F(rank)
    if not 0<r<=1:
        raise ValueError("invalid rank")
    pairs=tuple(pairs)
    if len({a.pair for a,b in pairs})!=len(pairs):
        raise ValueError("duplicate pairs")
    rows=[audit(a,b) for a,b in pairs]
    if not rows or any(state!="paired" for state,_ in rows):
        return None
    ordered=sorted(data[2] for _,data in rows)
    at=-(-r.numerator*len(ordered)//r.denominator)
    return ordered[at-1]


K=("fast", "task-A", "env-A", "reference-A")
A=Run("one","base",K,0,10,())
B=Run("one","probe",K,0,17,((2,4),(8,9)))


class Tests(unittest.TestCase):
    def test_budget(self):
        self.assertEqual(audit(A,B),("paired",(10,17,7,3,4)))
        self.assertEqual(audit(A,replace(B,end=9)),("paired",(10,9,-1,3,-4)))

    def test_unknown_incomparable(self):
        self.assertEqual(audit(A,replace(B,direct_spans=None)),("unknown",None))
        self.assertEqual(audit(A,replace(B,end=None)),("unknown",None))
        self.assertEqual(audit(A,replace(B,identity=("slow",*K[1:]))),("incomparable",None))
        with self.assertRaises(ValueError):
            audit(A,replace(B,direct_spans=((2,4),(3,5))))

    def test_tail(self):
        def pair(i,delta,missing=False):
            return replace(A,pair=str(i)),replace(B,pair=str(i),end=None if missing else 10+delta)
        rows=[pair(i,j) for i,j in enumerate([0,1,1,2,7])]
        self.assertEqual(tail(rows,"4/5"),2)
        self.assertEqual(tail(rows,"19/20"),7)
        self.assertIsNone(tail([*rows,pair(5,8,True)],1))


if __name__=="__main__":
    unittest.main(verbosity=2)
