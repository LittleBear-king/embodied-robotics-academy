"""Synthetic first-order parameter equivalence and external witness. No real device."""
from dataclasses import dataclass
from fractions import Fraction as Q
import math
import sys
import unittest

@dataclass(frozen=True)
class Model:
    name:str
    c:int
    k:int
    g:int

A=Model("A",2,4,6)
B=Model("B",4,8,12)
C=Model("C",2,8,12)
TS=(0,.25,.5,1,2)
UI=1

def signature(m):
    if min(m.c,m.k,m.g)<=0: raise ValueError("positive paper parameter required")
    return Q(m.g,m.k),Q(m.c,m.k)

def step(m,t,u=UI):
    if not math.isfinite(t) or t<0: raise ValueError("invalid paper time")
    h,tau=signature(m)
    return float(u*h)*(-math.expm1(-t/float(tau)))

def external(m,independent_force):
    signature(m)
    if type(independent_force) is not int: return None
    return Q(independent_force,m.k)

def survivors(models,force,band,compatible_scope=True):
    if not compatible_scope or band is None or type(force) is not int:
        return None
    lo,hi=band
    if lo>hi: raise ValueError("invalid paper witness")
    return tuple(m.name for m in models if lo<=external(m,force)<=hi)

class Tests(unittest.TestCase):
    def test_independent_ratio_and_time_constant(self):
        self.assertEqual(signature(A),(Q(3,2),Q(1,2)))
        self.assertEqual(signature(A),signature(B))
        self.assertAlmostEqual(step(A,1),1.5*(1-math.exp(-2)))
        for t in TS: self.assertEqual(step(A,t),step(B,t))
    def test_new_step_amplitude_does_not_break_equivalence(self):
        for t in TS: self.assertEqual(step(A,t,-3),step(B,t,-3))
        self.assertGreater(step(C,.25),step(A,.25))
    def test_known_external_force_separates(self):
        self.assertEqual((external(A,2),external(B,2)),(Q(1,2),Q(1,4)))
        self.assertEqual(survivors((A,B),2,(Q(9,20),Q(11,20))),("A",))
    def test_scope_and_band_distinguish_missing_from_neither(self):
        self.assertEqual(survivors((A,B),2,(Q(1,5),Q(11,20))),("A","B"))
        self.assertEqual(survivors((A,B),2,(Q(3,4),Q(7,8))),())
        self.assertIsNone(survivors((A,B),2,None))
        self.assertIsNone(survivors((A,B),2,(Q(0),Q(1)),False))
    def test_incompatible_parameter_rejected(self):
        with self.assertRaises(ValueError): signature(Model("bad",0,4,6))

if __name__=="__main__":
    if sys.argv[1:]==["--test"]: unittest.main(argv=[sys.argv[0]])
    elif len(sys.argv)==1:
        for m in (A,B,C): print(m.name,signature(m),[round(step(m,t),8) for t in TS],external(m,2))
        print("Fictional equation only, no real parameters, measurement, or authorization.")
    else: sys.exit("use --test or no argument")
