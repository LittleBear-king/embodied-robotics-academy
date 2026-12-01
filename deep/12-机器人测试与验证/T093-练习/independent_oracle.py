"""Toy same-source failure and independent negative control, no external target."""
from dataclasses import dataclass,replace
from fractions import Fraction as Q
import unittest
import sys

@dataclass(frozen=True)
class Record:
    key: str
    source_start: Q
    source_end: Q
    direct_duration: Q | None
    same_case: bool=True

SHORT=Record("short",Q(0),Q(2),Q(2))
LONG=Record("long",Q(0),Q(4),Q(4))
BOUND=Q(3)

def shared_scale(r): return (r.source_end-r.source_start)/2

def production_label(r): return shared_scale(r)<=BOUND

def copied_test(r): return shared_scale(r)<=BOUND

def independent(r):
    if not r.same_case or r.direct_duration is None: return None
    if not isinstance(r.direct_duration,Q) or r.direct_duration<0:
        raise ValueError("need nonnegative exact independent fixture")
    return r.direct_duration<=BOUND

def audit(r):
    direct=independent(r)
    if direct is None: return "ineligible or missing independent evidence"
    if production_label(r)!=direct: return "common premise missed witness"
    return "paper verdict agrees in this case"

class Tests(unittest.TestCase):
    def test_shared_controls_hide_false_accept(self):
        self.assertTrue(production_label(SHORT))
        self.assertTrue(production_label(LONG))
        self.assertEqual(production_label(LONG),copied_test(LONG))
        self.assertTrue(independent(SHORT))
        self.assertFalse(independent(LONG))
        self.assertEqual(audit(LONG),"common premise missed witness")
    def test_exact_boundary_and_negative_control(self):
        r=replace(SHORT,direct_duration=Q(3))
        self.assertTrue(independent(r))
        self.assertFalse(independent(replace(r,direct_duration=Q(31,10))))
    def test_an_offset_does_not_fix_gain(self):
        r=replace(LONG,source_start=Q(10),source_end=Q(14))
        self.assertEqual(shared_scale(r),shared_scale(LONG))
        self.assertEqual(audit(r),audit(LONG))
    def test_missing_not_same_as_zero(self):
        self.assertIsNone(independent(replace(SHORT,direct_duration=None)))
        self.assertTrue(independent(replace(SHORT,direct_duration=Q(0))))
        self.assertIsNone(independent(replace(SHORT,same_case=False)))
    def test_invalid_independent_input_rejected(self):
        with self.assertRaises(ValueError): independent(replace(SHORT,direct_duration=Q(-1)))

if __name__=="__main__":
    if sys.argv[1:]==["--test"]: unittest.main(argv=[sys.argv[0]])
    elif len(sys.argv)==1:
        for r in (SHORT,LONG,replace(LONG,direct_duration=None)):
            print(r.key,production_label(r),copied_test(r),independent(r),audit(r))
        print("Synthetic study only; no actual performance, safety or authority.")
    else: sys.exit("use --test or no argument")
