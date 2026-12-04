"""Offline synthetic stage baseline. No real training, simulator or hardware."""
from dataclasses import dataclass, replace
from fractions import Fraction as Q
from itertools import product, permutations
import json
import sys
import unittest

VERSION = "paper-small-baseline-v1"
TRAIN_ROWS = (("T0",0,2),("T1",1,2),("T2",2,1),("T3",3,1))
TRAIN_PLAN = {"T0","T1","T2","T3"}
TEST_PLAN = {"Q0","Q1","Q2","Q3"}
DEADLINE = 100
MAX_TICKS = 2

@dataclass(frozen=True)
class Case:
    pilot: str
    cue: int
    max_safe: int
    target_mm: int
    available_ms: int

CASES = (Case("Q0",1,2,4,55),Case("Q1",2,1,2,75),
         Case("Q2",1,1,2,95),Case("Q3",3,1,2,115))

def fit(rows):
    if len(rows)!=len(TRAIN_PLAN) or {x[0] for x in rows}!=TRAIN_PLAN:
        raise ValueError("training-plan")
    if any(type(x) is not int or not 0 <= x <= 3 or type(y) is not int or y not in (1,2)
           for _,x,y in rows):
        raise ValueError("training-record")
    for k in range(5):
        if all(choose(k,x)==y for _,x,y in rows):
            return k
    raise ValueError("no-fitting-threshold")

def choose(threshold,cue):
    return 1 if cue >= threshold else 2

def trial(action,s):
    if any(type(x) is not int for x in (action,s.cue,s.max_safe,s.target_mm,s.available_ms)):
        raise ValueError("integer-field")
    if (action not in (1,2) or not 0<=s.cue<=3 or s.max_safe not in (1,2)
            or s.target_mm<=0 or s.available_ms<0):
        raise ValueError("case-range")
    if s.available_ms > DEADLINE:
        return dict(status="not_verified",reason="receipt_after_cutoff",ticks=None,progress_mm=None)
    dist=0
    for t in range(1,MAX_TICKS+1):
        if action>s.max_safe:
            return dict(status="failure",reason="paper_fall",ticks=t,progress_mm=dist)
        dist+=action
        if dist>=s.target_mm:
            return dict(status="success",reason="target",ticks=t,progress_mm=dist)
    return dict(status="failure",reason="budget_without_target",ticks=MAX_TICKS,progress_mm=dist)

def suite(train, cases):
    if len(cases)!=len(TEST_PLAN) or {x.pilot for x in cases} != TEST_PLAN:
        raise ValueError("evaluation-plan")
    if TEST_PLAN & TRAIN_PLAN:
        raise ValueError("split")
    threshold=fit(train)
    results={}
    for k in ("fast","cue"):
        scores={s.pilot:trial(2 if k=="fast" else choose(threshold,s.cue),s) for s in cases}
        success=sum(x["status"]=="success" for x in scores.values())
        unknown=sum(x["status"]=="not_verified" for x in scores.values())
        results[k]=dict(rows=scores,success=success,resolved=len(scores)-unknown,
                        all_success_bounds=[str(Q(success,len(scores))),
                                             str(Q(success+unknown,len(scores)))])
    return dict(contract=VERSION,train_rows=len(train),threshold=threshold,planned=len(cases),
                max_ticks=MAX_TICKS,deadline_ms=DEADLINE,results=results)

class Verify(unittest.TestCase):
    def test_fixed(self):
        r=suite(TRAIN_ROWS,CASES)
        self.assertEqual(r["threshold"],2)
        a,b=(r["results"][k] for k in ("fast","cue"))
        self.assertEqual((a["success"],b["success"]),(1,2))
        self.assertEqual(a["all_success_bounds"],["1/4","1/2"])
        self.assertEqual(b["all_success_bounds"],["1/2","3/4"])
        self.assertEqual(b["rows"]["Q2"]["reason"],"paper_fall")
        self.assertIsNone(b["rows"]["Q3"]["ticks"])

    def test_independent_step_grid(self):
        cells=0
        for a,safe,goal,receipt in product((1,2),(1,2),range(1,7),(99,100,101)):
            point=Case("Q0",0,safe,goal,receipt)
            r=trial(a,point)
            if receipt==101:
                expected=("not_verified",None,None)
            elif a>safe:
                expected=("failure",1,0)
            else:
                needed=(goal+a-1)//a
                n=min(needed,2)
                expected=("success" if needed<=2 else "failure",n,n*a)
            self.assertEqual((r["status"],r["ticks"],r["progress_mm"]),expected)
            cells+=1
        self.assertEqual(cells,72)

    def test_order(self):
        expected=suite(TRAIN_ROWS,CASES)
        for x in permutations(TRAIN_ROWS):
            self.assertEqual(suite(x,CASES),expected)
        for x in permutations(CASES):
            self.assertEqual(suite(TRAIN_ROWS,x),expected)

    def test_plan_rejected(self):
        for rows in (TRAIN_ROWS[:-1],TRAIN_ROWS[:-1]+(TRAIN_ROWS[0],),
                     TRAIN_ROWS[:-1]+(("Q0",3,1),),
                     TRAIN_ROWS[:-1]+(("T3",3,2),)):
            with self.assertRaises(ValueError):
                fit(rows)
        with self.assertRaises(ValueError):
            suite(TRAIN_ROWS,CASES[1:])
        with self.assertRaises(ValueError):
            suite(TRAIN_ROWS,CASES[:-1]+(replace(CASES[-1],pilot="T0"),))

    def test_late_and_shift(self):
        self.assertEqual(trial(1,CASES[-1])["status"],"not_verified")
        self.assertEqual(trial(1,replace(CASES[-1],available_ms=100))["status"],"success")
        action=choose(2,CASES[2].cue)
        self.assertEqual(trial(action,CASES[2])["reason"],"paper_fall")
        self.assertEqual(trial(1,CASES[2])["status"],"success")

    def test_same_rule_not_same_goal(self):
        a=trial(1,replace(CASES[1],target_mm=2))
        b=trial(1,replace(CASES[1],target_mm=3))
        self.assertEqual(a["status"],"success")
        self.assertEqual(b["reason"],"budget_without_target")

if __name__=="__main__":
    if sys.argv[1:]==["report"]:
        print(json.dumps(suite(TRAIN_ROWS,CASES),sort_keys=True))
    else:
        unittest.main(verbosity=2)
