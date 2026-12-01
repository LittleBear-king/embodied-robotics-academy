"""Synthetic internal metrics and an independent user task label, no actual product."""
from dataclasses import dataclass, replace
from fractions import Fraction as Q
import sys
import unittest

@dataclass(frozen=True)
class Row:
    key: str
    latency: Q | None
    completion: bool | None
    user_goal: bool | None
    same_scope: bool=True

BASE=(
    Row("both",Q(2),True,True),
    Row("technical-only",Q(2),True,False),
    Row("goal-only",Q(4),True,True),
    Row("neither",Q(4),False,False),
    Row("user missing",Q(2),True,None),
    Row("technical missing",None,True,True),
)

def labels(r):
    if not r.key or (r.latency is not None and (not isinstance(r.latency,Q) or r.latency<0)):
        raise ValueError("need paper identity and nonnegative exact latency")
    if any(x is not None and type(x)!=bool for x in (r.completion,r.user_goal)):
        raise ValueError("explicit paper truth status required")
    if type(r.same_scope)!=bool: raise ValueError("explicit scope status required")
    if not r.same_scope: return "out of scope","out of scope"
    tech=("unknown" if r.latency is None or r.completion is None else
          "pass" if r.completion and r.latency<=3 else "fail")
    user=("unknown" if r.user_goal is None else "pass" if r.user_goal else "fail")
    return tech,user

def groups(rows):
    if len({r.key for r in rows})!=len(rows): raise ValueError("duplicate attempt")
    return {r.key:labels(r) for r in rows}

class Tests(unittest.TestCase):
    def test_exact_cross_table(self):
        self.assertEqual(tuple(groups(BASE).values()),
                         (("pass","pass"),("pass","fail"),("fail","pass"),
                          ("fail","fail"),("pass","unknown"),("unknown","pass")))
    def test_only_change_user_evidence_not_internal_metric(self):
        self.assertEqual(labels(replace(BASE[0],user_goal=False)),("pass","fail"))
    def test_only_change_technical_evidence(self):
        self.assertEqual(labels(replace(BASE[0],latency=Q(3))),("pass","pass"))
        self.assertEqual(labels(replace(BASE[0],latency=Q(31,10))),("fail","pass"))
    def test_unknown_and_scope_are_not_fail(self):
        self.assertEqual(labels(replace(BASE[0],same_scope=False)),("out of scope",)*2)
        self.assertEqual(labels(replace(BASE[0],user_goal=None)),("pass","unknown"))
    def test_bad_input_or_duplicate(self):
        with self.assertRaises(ValueError): groups((BASE[0],BASE[0]))
        with self.assertRaises(ValueError): labels(replace(BASE[0],user_goal=1))

if __name__=="__main__":
    if sys.argv[1:]==["--test"]: unittest.main(argv=[sys.argv[0]])
    elif len(sys.argv)==1:
        for name,value in groups(BASE).items(): print(name,value)
        print("Synthetic labels only; no actual user data or deployment claim")
    else: sys.exit("use --test or no argument")
