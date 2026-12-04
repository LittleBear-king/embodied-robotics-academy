"""Paper-only envelope on fabricated observations. Does not command motion."""
from dataclasses import dataclass,replace
from itertools import product
import sys
import unittest

@dataclass(frozen=True)
class Row:
    tick: int
    progress: int | None
    edge: int | None
    effort: int
    stop: bool = False
    revision: str = "paper-rb008-v1"

@dataclass(frozen=True)
class Verdict:
    outcome: str
    tick: int
    requested: str
    reasons: tuple

def grade(rows, horizon=4):
    if type(horizon) is not int or horizon<1:
        raise ValueError("horizon")
    for i,r in enumerate(rows,1):
        if type(r.tick) is not int or r.tick!=i or r.revision!="paper-rb008-v1":
            raise ValueError("record identity")
        if (type(r.stop) is not bool or type(r.effort) is not int or r.effort<0
                or any(x is not None and type(x) is not int for x in (r.edge,r.progress))):
            raise ValueError("record shape")
        reasons=[]
        if r.stop:
            reasons.append("STOP_REQUEST")
        if r.edge is not None and abs(r.edge)>2:
            reasons.append("OUTSIDE")
        if reasons:
            return Verdict("VETO",i,"NO_NEW_INTENT",tuple(reasons))
        if r.progress is None or r.edge is None:
            return Verdict("UNKNOWN",i,"NO_NEW_INTENT",("MISSING_EVIDENCE",))
        if r.progress>=6:
            return Verdict("SUCCESS",i,"END",("TASK_REACHED",))
        if i==horizon:
            return Verdict("TRUNCATED",i,"END",("HORIZON",))
    return Verdict("INCOMPLETE",len(rows),"NO_NEW_INTENT",("TRACE_ENDED",))

def score(rows):
    """Deliberately incomplete nominal metric, not an acceptance rule."""
    return rows[-1].progress,sum(r.effort for r in rows)

GOOD=(Row(1,2,1,1),Row(2,4,2,1),Row(3,6,1,1))
STACK={
    "nominal":GOOD,
    "same_reward_bad_prefix":(GOOD[0],replace(GOOD[1],edge=3),GOOD[2]),
    "same_tick_goal_and_stop":(GOOD[0],GOOD[1],replace(GOOD[2],stop=True)),
    "missing":(GOOD[0],replace(GOOD[1],edge=None),GOOD[2]),
    "incomplete":GOOD[:2],
    "time_limit":(GOOD[0],GOOD[1],replace(GOOD[2],progress=5),Row(4,5,0,1)),
}

class Cases(unittest.TestCase):
    def test_six_paths(self):
        self.assertEqual([grade(x).outcome for x in STACK.values()],
                         ["SUCCESS","VETO","VETO","UNKNOWN","INCOMPLETE","TRUNCATED"])

    def test_same_metric_distinct_decisions(self):
        bad=STACK["same_reward_bad_prefix"]
        self.assertEqual(score(GOOD),score(bad))
        self.assertEqual(GOOD[-1],bad[-1])
        self.assertEqual(grade(bad),Verdict("VETO",2,"NO_NEW_INTENT",("OUTSIDE",)))

    def test_multi_veto_and_unknown_priority(self):
        x=(Row(1,6,3,1,True),)
        self.assertEqual(grade(x),Verdict("VETO",1,"NO_NEW_INTENT",("STOP_REQUEST","OUTSIDE")))
        self.assertEqual(grade((Row(1,None,None,1,True),)).outcome,"VETO")
        self.assertEqual(grade((Row(1,6,None,1),)).outcome,"UNKNOWN")
        self.assertEqual(grade((Row(1,None,3,1),)).outcome,"VETO")

    def test_closed_envelope(self):
        for e in (-3,-2,0,2,3):
            self.assertEqual(grade((Row(1,6,e,0),)).outcome,
                             "SUCCESS" if abs(e)<=2 else "VETO")

    def test_small_truth_grid(self):
        for edge,stop,end in product((None,-3,-2,0,2,3),(False,True),(False,True)):
            v=grade((Row(1,6 if end else 0,edge,1,stop),))
            self.assertEqual(v.outcome=="SUCCESS",
                             end and not stop and edge is not None and abs(edge)<=2)
            if stop or edge in (-3,3):
                self.assertEqual(v.requested,"NO_NEW_INTENT")

    def test_identity_and_horizon(self):
        for r in (replace(GOOD[0],tick=2),replace(GOOD[0],revision="other")):
            with self.assertRaises(ValueError):
                grade((r,))
        with self.assertRaisesRegex(ValueError,"record shape"):
            grade((replace(GOOD[0],edge=True),))
        self.assertEqual(grade(GOOD,horizon=3).outcome,"SUCCESS")
        self.assertEqual(grade(GOOD[:2],horizon=2).outcome,"TRUNCATED")

if __name__=="__main__":
    if sys.argv[1:]==["report"]:
        print("paper-rb008-v1; edge and progress in abstract grid units")
        for k,x in STACK.items():
            print(k,score(x),grade(x))
    else:
        unittest.main()
