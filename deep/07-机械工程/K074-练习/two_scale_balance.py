"""Fictional planar statics and witnesses, no real weigh-in or handling."""
from dataclasses import dataclass,replace
from fractions import Fraction as Q
import sys
import unittest

@dataclass(frozen=True)
class Opening:
    key:str
    span:int
    left:int
    right:int
    total:int | None
    witness_x:Q | None
    same_scope:bool=True
    external_moment:int=0 # additional known counterclockwise external moment
    centered:bool=True # stationary, planar, valid reaction geometry in paper problem

A=Opening("paper-a",10,12,8,20,Q(4))
B=Opening("paper-b",12,12,8,20,Q(4))
MOMENT=Opening("paper-moment",10,13,7,20,Q(4),external_moment=10)

def audit(r):
    if not r.same_scope or not r.centered or r.span<=0:
        return {"state":"not comparable paper geometry"}
    total=r.left+r.right
    if r.left<0 or r.right<0 or total<=0:
        return {"state":"not the stated two-support case"}
    x=Q(r.right*r.span+r.external_moment,total)
    # force and moment residual against witnesses, not against values fitted from the same two scales
    f=None if r.total is None else total-r.total
    m=None if r.total is None or r.witness_x is None else r.right*r.span+r.external_moment-r.total*r.witness_x
    return {"state":"estimated from paper reactions","x":x,
            "force_residual":f,"moment_residual":m,"real_validation":False}

class Test(unittest.TestCase):
    def test_independent_inverse(self):
        w,x,L=20,4,10
        self.assertEqual((Q(w*(L-x),L),Q(w*x,L)),(12,8))
        self.assertEqual(audit(A)["x"],Q(4))
        self.assertEqual((audit(A)["force_residual"],audit(A)["moment_residual"]),(0,0))
    def test_second_opening_discovers_bias_even_when_total_matches(self):
        self.assertEqual(audit(B)["force_residual"],0)
        self.assertEqual(audit(B)["x"],Q(24,5))
        self.assertEqual(audit(B)["moment_residual"],16)
    def test_external_signed_couple(self):
        self.assertEqual(audit(MOMENT)["x"],Q(4))
        self.assertEqual(audit(replace(MOMENT,external_moment=0))["x"],Q(7,2))
    def test_missing_and_self_fit_not_independent(self):
        self.assertIsNone(audit(replace(A,total=None))["force_residual"])
        self.assertIsNone(audit(replace(A,witness_x=None))["moment_residual"])
    def test_invalid_scope_support_and_geometry(self):
        for bad in (replace(A,centered=False),replace(A,span=0),replace(A,left=-1),replace(A,same_scope=False)):
            self.assertNotIn("x",audit(bad))
        self.assertFalse(audit(A)["real_validation"])

if __name__=="__main__":
    if sys.argv[1:]==["--test"]: unittest.main(argv=[sys.argv[0]])
    elif len(sys.argv)==1:
        for r in (A,B,MOMENT): print(r.key,audit(r))
        print("Paper equilibrium only. No physical procedure, subjects or validation.")
    else: sys.exit("use --test or no argument")
