"""Offline synthetic, exact time-budget comparisons using integer milliseconds."""
from dataclasses import dataclass, replace
from itertools import permutations, product
import json
import sys
import unittest

VERSION = "paper-time-budget-v1"
BUDGET = 100
TARGET = 8
N = 10

@dataclass(frozen=True)
class Receipt:
    arm: str
    trial: str
    checkpoint: int
    ready: int
    finish: int
    available: int
    passes: int
    opportunities: int = N
    clock: str = "virtual-elapsed-ms-v1"
    evaluation: str = "fixed-ten-task-suite-v1"
    contract: str = VERSION

def score(arm, trial, rows):
    seen = set()
    timely = []
    late = []
    for r in rows:
        if (r.arm,r.trial,r.evaluation,r.contract,r.clock) != (
                arm,trial,"fixed-ten-task-suite-v1",VERSION,"virtual-elapsed-ms-v1"):
            raise ValueError("identity")
        if any(type(x) is not int for x in (r.checkpoint,r.ready,r.finish,
                r.available,r.passes,r.opportunities)):
            raise ValueError("integer-field")
        if r.checkpoint < 1 or not 0 <= r.ready <= r.finish <= r.available:
            raise ValueError("order")
        if r.opportunities != N or not 0 <= r.passes <= N:
            raise ValueError("denominator")
        if r.checkpoint in seen:
            raise ValueError("duplicate")
        seen.add(r.checkpoint)
        (timely if r.available <= BUDGET else late).append(r)
    witnesses=[r for r in timely if r.passes >= TARGET]
    first=min(witnesses,key=lambda r:(r.available,r.checkpoint)) if witnesses else None
    return dict(status="hit" if first else "not_verified_by_cutoff",
                hit_ms=first.available if first else None,
                witness=first.checkpoint if first else None,
                timely_receipts=len(timely), late_audit_receipts=len(late))

CASES={
    ("A","P1"):(Receipt("A","P1",1,25,45,50,7),Receipt("A","P1",2,64,80,85,9)),
    ("B","P1"):(Receipt("B","P1",1,23,40,45,7),Receipt("B","P1",2,55,89,95,8)),
    ("A","P2"):(Receipt("A","P2",1,70,95,100,8),),
    ("B","P2"):(Receipt("B","P2",1,70,91,115,9),),
}

def compare(cases):
    if set(cases) != {(a,k) for a in ("A","B") for k in ("P1","P2")}:
        raise ValueError("plan")
    result={k:{a:score(a,k,cases[(a,k)]) for a in ("A","B")} for k in ("P1","P2")}
    deltas={}
    for k,p in result.items():
        if all(p[a]["status"]=="hit" for a in ("A","B")):
            deltas[k]=p["B"]["hit_ms"]-p["A"]["hit_ms"]
    return dict(contract=VERSION,budget_ms=BUDGET,target="8/10",pairs=result,
                planned_pairs=2,both_hit_deltas_ms=deltas)

class Verify(unittest.TestCase):
    def test_fixed(self):
        r=compare(CASES)
        self.assertEqual(r["both_hit_deltas_ms"],{"P1":10})
        self.assertEqual(r["pairs"]["P2"]["A"]["hit_ms"],100)
        self.assertIsNone(r["pairs"]["P2"]["B"]["hit_ms"])
        self.assertEqual(r["pairs"]["P2"]["B"]["late_audit_receipts"],1)

    def test_cartesian_deadline_and_quality(self):
        cases=0
        for available,passes,ready in product(range(97,104),range(6,11),range(90,93)):
            r=Receipt("A","P1",1,ready,95,available,passes)
            expected=available in (97,98,99,100) and passes in (8,9,10)
            self.assertEqual(score("A","P1",[r])["status"]=="hit",expected)
            cases+=1
        self.assertEqual(cases,105)

    def test_order_by_availability_and_tie(self):
        rows=(Receipt("A","P1",1,20,30,61,9),
              Receipt("A","P1",2,21,35,59,8),
              Receipt("A","P1",3,22,40,59,10))
        for x in permutations(rows):
            d=score("A","P1",x)
            self.assertEqual((d["hit_ms"],d["witness"]),(59,2))

    def test_invalid_receipts(self):
        r=CASES[("A","P2")][0]
        for kw in ({"trial":"P1"},{"contract":"v2"},{"clock":"realtime"},
                   {"evaluation":"different-ten"},{"finish":101},{"passes":11},
                   {"opportunities":8},{"passes":True},{"checkpoint":0}):
            with self.assertRaises(ValueError):
                score("A","P2",[replace(r,**kw)])
        with self.assertRaises(ValueError):
            score("A","P2",[r,r])

    def test_checkpoint_availability_not_compute_finish(self):
        r=CASES[("B","P2")][0]
        self.assertLess(r.finish,BUDGET)
        self.assertNotEqual(score("B","P2",[r])["status"],"hit")
        self.assertEqual(score("B","P2",[replace(r,available=100)])["status"],"hit")

    def test_plan_and_empty(self):
        self.assertEqual(score("A","P1",[])["status"],"not_verified_by_cutoff")
        bad=CASES.copy()
        del bad[("B","P2")]
        with self.assertRaises(ValueError):
            compare(bad)

if __name__=="__main__":
    if sys.argv[1:]==["report"]:
        print(json.dumps(compare(CASES),sort_keys=True))
    else:
        unittest.main(verbosity=2)
