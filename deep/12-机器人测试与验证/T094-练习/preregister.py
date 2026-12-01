"""Frozen paper protocol and independently auditable deviations."""
from dataclasses import dataclass, replace
from fractions import Fraction as Q
import sys
import unittest

@dataclass(frozen=True)
class Plan:
    key: str
    primary: str
    units: tuple
    missing: str

@dataclass(frozen=True)
class Row:
    id: str
    primary: Q | None
    secondary: Q | None

PLAN=Plan("paper-v1","primary",tuple("abcdefgh"),"do not impute")
DATA=tuple(Row(k,Q(2 if i<2 else -1),Q(1)) for i,k in enumerate(PLAN.units))

def assess(plan,rows,metric="primary",intended_action="fixed endpoint"):
    if tuple(dict.fromkeys(r.id for r in rows))!=tuple(r.id for r in rows):
        raise ValueError("duplicate unit")
    if any(x is not None and not isinstance(x,Q) for r in rows for x in (r.primary,r.secondary)):
        raise ValueError("need exact synthetic data")
    if plan!=PLAN or metric not in ("primary","secondary"):
        raise ValueError("unknown frozen paper design or metric")
    eligible={row.id:row for row in rows}
    available=tuple(getattr(eligible[k],metric) for k in plan.units
                    if k in eligible and getattr(eligible[k],metric) is not None)
    deviations=[]
    if metric!=plan.primary: deviations.append("changed primary, exploratory")
    if intended_action!="fixed endpoint": deviations.append("stopping rule changed")
    if set(eligible)!=set(plan.units): deviations.append("unit roster differs")
    if len(available)!=len(plan.units): deviations.append("incomplete primary/selected observations")
    if deviations: return ("deviation retained",None,tuple(deviations))
    return ("paper fixed analysis",sum(available)/len(plan.units),())

class Tests(unittest.TestCase):
    def test_full_primary_and_no_result_rewritten(self):
        self.assertEqual(assess(PLAN,DATA),("paper fixed analysis",Q(-1,4),()))
        self.assertEqual(sum(r.primary for r in DATA),Q(-2))
    def test_early_cut_good_prefix_noncertified(self):
        self.assertEqual(sum(r.primary for r in DATA[:2])/2,Q(2))
        self.assertIn("stopping rule changed",assess(PLAN,DATA[:2],intended_action="first green")[2])
        self.assertIsNone(assess(PLAN,DATA[:2])[1])
    def test_secondary_positive_not_primary(self):
        self.assertEqual(assess(PLAN,DATA,"secondary"),
                         ("deviation retained",None,("changed primary, exploratory",)))
    def test_missing_not_zero_and_outside_not_replacement(self):
        a=(replace(DATA[0],primary=None),)+DATA[1:]
        self.assertIn("incomplete primary/selected observations",assess(PLAN,a)[2])
        self.assertIn("unit roster differs",assess(PLAN,DATA[:-1]+(Row("x",Q(0),Q(0)),))[2])
    def test_duplicate_and_issue_unknown(self):
        with self.assertRaises(ValueError): assess(PLAN,DATA+(DATA[0],))
        with self.assertRaises(ValueError): assess(replace(PLAN,primary="secondary"),DATA)

if __name__=="__main__":
    if sys.argv[1:]==["--test"]: unittest.main(argv=[sys.argv[0]])
    elif len(sys.argv)==1:
        for data,metric,stop in ((DATA,"primary","fixed endpoint"),
                                 (DATA[:2],"primary","first green"),
                                 (DATA,"secondary","fixed endpoint")):
            print(assess(PLAN,data,metric,stop))
        print("Paper design only; no actual collection or experiment.")
    else: sys.exit("use --test or no argument")
