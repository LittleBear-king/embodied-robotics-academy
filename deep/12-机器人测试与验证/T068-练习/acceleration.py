"""Exact synthetic failure-time families; never a product prediction."""
from fractions import Fraction as Q
import sys
import unittest

A=(Q(12),Q(20),Q(36))
B=(Q(6),Q(10),Q(18))
C=(Q(3),Q(10),Q(24))
WEAK=(Q(4),Q(14),Q(22))
PAIRS=(Q(1,4),Q(1,2),Q(3,4))

def validate(*families):
    if any(len(f)!=3 or any(not isinstance(t,Q) or t<=0 for t in f)
           or any(a>=b for a,b in zip(f,f[1:])) for f in families):
        raise ValueError("need three distinct ordered positive exact times")

def ratios(use, test):
    validate(use,test)
    return tuple(x/y for x,y in zip(use,test))

def compatible(use,test,tolerance=Q(0)):
    if not isinstance(tolerance,Q) or tolerance<0:
        raise ValueError("nonnegative exact tolerance required")
    r=ratios(use,test)
    return max(r)-min(r)<=tolerance

def earliest(target, other):
    if not target or len(target)!=len(other) or any(
            not isinstance(t,Q) or t<=0 for t in (*target,*other)):
        raise ValueError("paired units with positive exact times required")
    return tuple((min(t,o),("target" if t<o else "other" if o<t else "ambiguous"))
                 for t,o in zip(target,other))

class Evidence(unittest.TestCase):
    def test_exact_common_clock(self):
        self.assertEqual(ratios(A,B),(Q(2),)*3)
        self.assertTrue(compatible(A,B))
        self.assertEqual(tuple(t*2 for t in B),A)
    def test_same_middle_not_same_shape(self):
        self.assertEqual(B[1],C[1])
        self.assertEqual(ratios(A,C),(Q(4),Q(2),Q(3,2)))
        self.assertFalse(compatible(A,C,Q(1,2)))
        self.assertEqual(C[2]/C[0],Q(8))
        self.assertEqual(A[2]/A[0],Q(3))
    def test_distinct_failure_signature_and_censoring(self):
        self.assertEqual(earliest(B,WEAK),((Q(4),"other"),(Q(10),"target"),(Q(18),"target")))
        self.assertEqual(earliest((Q(6),),(Q(6),)),((Q(6),"ambiguous"),))
    def test_ambiguous_or_invalid_input(self):
        for values in ((Q(0),Q(1),Q(2)),(Q(1),Q(1),Q(2)),(1,2,3),(Q(1),)):
            with self.assertRaises(ValueError): ratios(A,values)
        with self.assertRaises(ValueError): earliest(B,())
        with self.assertRaises(ValueError): compatible(A,B,Q(-1))
    def test_same_visible_ledger_hides_distinct_late_events(self):
        alternate=(Q(100),B[1],B[2])
        self.assertNotEqual(alternate[0],B[0])
        self.assertEqual(earliest(B,WEAK),earliest(alternate,WEAK))
        with self.assertRaises(ValueError): earliest((Q(0),),(Q(1),))

    def test_swapping_families_inverts_aligned_ratios(self):
        self.assertEqual(ratios(B,A),(Q(1,2),)*3)
        self.assertEqual(tuple(x*y for x,y in zip(ratios(A,C),ratios(C,A))),(Q(1),)*3)

if __name__=="__main__":
    if sys.argv[1:]==["--test"]: unittest.main(argv=[sys.argv[0]])
    elif len(sys.argv)==1:
        for label,row in (("same observed ratios",B),("same median only",C)):
            print(label, "probabilities", PAIRS, "use/test",ratios(A,row))
        print("first observed on paired synthetic units:",earliest(B,WEAK))
        print("toy evidence only, no actual temperature or lifetime")
    else: sys.exit("use --test or no argument")
