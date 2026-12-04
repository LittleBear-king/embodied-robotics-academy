"""Offline synthetic task milestone and independent paper safety proxy."""
from dataclasses import dataclass, replace
from itertools import product, permutations
import json
import sys
import unittest

VERSION="paper-goal-plus-fall-v1"
FRAME="paper-forward-up"
SLOTS=7
DT=10
GOAL=60
FLOOR=40

@dataclass(frozen=True)
class Sample:
    run: str
    slot: int
    ms: int
    progress_mm: int | None
    clearance_mm: int | None
    frame: str=FRAME
    version: str=VERSION

def make(run, progress, clearance):
    return tuple(Sample(run,i,i*DT,x,h) for i,(x,h) in enumerate(zip(progress,clearance)))

def evaluate(run,rows):
    catalog={}
    for r in rows:
        if (r.run,r.frame,r.version)!=(run,FRAME,VERSION):
            raise ValueError("identity")
        if type(r.slot) is not int or not 0<=r.slot<SLOTS or r.slot in catalog:
            raise ValueError("slot")
        if type(r.ms) is not int or r.ms!=r.slot*DT:
            raise ValueError("timestamp")
        if any(x is not None and type(x) is not int for x in (r.progress_mm,r.clearance_mm)):
            raise ValueError("quantity")
        if r.clearance_mm is not None and r.clearance_mm<0:
            raise ValueError("clearance")
        catalog[r.slot]=(r.progress_mm,r.clearance_mm)
    x,h=zip(*(catalog.get(i,(None,None)) for i in range(SLOTS)))
    goal=next((i*DT for i in range(1,SLOTS)
               if all(v is not None and v>=GOAL for v in x[i-1:i+1])),None)
    fall=next((i*DT for i,v in enumerate(h) if v is not None and v<FLOOR),None)
    goal_state="hit" if goal is not None else "unknown" if None in x else "miss"
    guard="paper_low" if fall is not None else "unknown" if None in h else "observed_clear_grid"
    decision=("reject_low_witness" if fall is not None else "reject_no_goal" if goal_state=="miss"
              else "pass_paper_contract" if goal_state=="hit" and guard=="observed_clear_grid"
              else "withhold_unknown")
    relation=(None if goal is None or fall is None else "goal_confirmation_earlier" if goal<fall
              else "low_witness_earlier" if fall<goal else "same_sample")
    return dict(goal=goal_state,guard=guard,decision=decision,observed_relation=relation,
                first_goal_confirmation_ms=goal,first_low_witness_ms=fall,
                missing_progress_slots=[i for i,v in enumerate(x) if v is None],
                missing_clearance_slots=[i for i,v in enumerate(h) if v is None])

P=(0,30,60,64,65,65,65)
A=make("A",P,(80,70,63,55,33,31,31))
B=make("B",(0,20,40,60,62,62,62),(80,66,61,58,49,44,40))
C=make("C",P,(80,70,63,55,None,45,42))
D=make("D",(0,20,40,52,59,59,59),(80,73,64,57,50,45,40))
E=make("E",P,(80,70,63,38,36,35,35))

def report():
    records={k:evaluate(k,x) for k,x in (("A",A),("B",B),("C",C),("D",D),("E",E))}
    return dict(version=VERSION,units={"position":"mm","time":"ms"},slots=SLOTS,
                dt_ms=DT,goal_mm=GOAL,clearance_floor_mm=FLOOR,records=records,
                planned=len(records),goals=sum(x["goal"]=="hit" for x in records.values()),
                paper_pass=sum(x["decision"]=="pass_paper_contract" for x in records.values()))

class Verify(unittest.TestCase):
    def test_known_counterexamples(self):
        d=report()
        self.assertEqual((d["goals"],d["paper_pass"]),(4,1))
        a,e=(d["records"][k] for k in ("A","E"))
        self.assertEqual((a["first_goal_confirmation_ms"],a["first_low_witness_ms"]),(30,40))
        self.assertEqual(a["observed_relation"],"goal_confirmation_earlier")
        self.assertEqual(e["observed_relation"],"same_sample")

    def test_independent_grid(self):
        cases=0
        for x,y,z,a,b in product((59,60,None),(59,60,None),(59,60,None),
                                 (39,40,None),(39,40,None)):
            d=evaluate("T",make("T",(0,x,y,z,0,0,0),(80,a,b,80,80,80,80)))
            match=any(p==q==60 for p,q in ((x,y),(y,z)))
            expected_g="hit" if match else "unknown" if None in (x,y,z) else "miss"
            expected_s="paper_low" if 39 in (a,b) else "unknown" if None in (a,b) else "observed_clear_grid"
            self.assertEqual((d["goal"],d["guard"]),(expected_g,expected_s))
            cases+=1
        self.assertEqual(cases,243)

    def test_tail_missing_and_prefix_not_enough(self):
        c=evaluate("C",C)
        self.assertEqual((c["goal"],c["decision"]),("hit","withhold_unknown"))
        d=evaluate("A",A[:4])
        self.assertEqual((d["goal"],d["guard"]),("hit","unknown"))
        self.assertEqual(d["missing_clearance_slots"],[4,5,6])

    def test_missing_progress_does_not_erase_low(self):
        y=evaluate("T",make("T",(0,None,None,0,0,0,0),(80,80,39,80,80,80,80)))
        self.assertEqual((y["goal"],y["decision"]),("unknown","reject_low_witness"))

    def test_bad_context_rejected(self):
        for kw in ({"run":"B"},{"frame":"body"},{"version":"unknown"},
                   {"ms":11},{"slot":7},{"progress_mm":True},{"clearance_mm":-1}):
            with self.assertRaises(ValueError):
                evaluate("A",(replace(A[0],**kw),)+A[1:])
        with self.assertRaises(ValueError):
            evaluate("A",A+(A[-1],))

    def test_reorder_prefix(self):
        base=evaluate("B",B)
        for p in permutations(B[:4]):
            self.assertEqual(evaluate("B",p+B[4:]),base)

if __name__=="__main__":
    if sys.argv[1:]==["report"]:
        print(json.dumps(report(),sort_keys=True))
    else:
        unittest.main(verbosity=2)
