"""Synthetic clearance interval arithmetic, not a bearing selection or adjustment."""
from fractions import Fraction as F
from itertools import product
import unittest

INITIAL = (18,22)  # paper micrometers
FIT_DROP = (4,6)   # positive paper reduction, micrometers
# Both coefficients are defined on the same paper clearance coordinate.
KI = KO = F(6,25) # paper micrometers per temperature increment
SCENARIOS = {
    "A": ((5,8),(2,5)),     # (inner delta interval, outer delta interval)
    "B": ((60,80),(5,15)),
    "C": ((80,95),(-3,2)),
}


def exact(x):
    if isinstance(x,F) or type(x) is int:
        return F(x)
    raise ValueError("paper integers or exact fractions only")


def pair(p):
    lo,hi=map(exact,p)
    if lo>hi:
        raise ValueError("interval reversed")
    return lo,hi


def envelope(initial,fit_drop,inner,outer,ki=KI,ko=KO):
    c0,c1=pair(initial)
    f0,f1=pair(fit_drop)
    i0,i1=pair(inner)
    o0,o1=pair(outer)
    ki,ko=exact(ki),exact(ko)
    if min(ki,ko)<0 or f0<0:
        raise ValueError("nonnegative fit drop and thermal factors")
    mounted=(c0-f1,c1-f0)
    thermal=(ko*o0-ki*i1, ko*o1-ki*i0)
    return mounted,thermal,(mounted[0]+thermal[0],mounted[1]+thermal[1])


def classify(p):
    lo,hi=pair(p)
    return ("MODEL_POSITIVE_ONLY" if lo>0 else
            "MODEL_NEGATIVE_ONLY" if hi<0 else "ZERO_NOT_EXCLUDED")


class Checks(unittest.TestCase):
    def test_three_synthetic_intervals(self):
        expected=((F(264,25),18),(-6,F(36,5)),(F(-288,25),F(-18,25)))
        states=("MODEL_POSITIVE_ONLY","ZERO_NOT_EXCLUDED","MODEL_NEGATIVE_ONLY")
        for (i,o),e,s in zip(SCENARIOS.values(),expected,states):
            m,t,p=envelope(INITIAL,FIT_DROP,i,o)
            self.assertEqual(m,(12,18))
            self.assertEqual(p,e)
            self.assertEqual(classify(p),s)

    def test_independent_all_corners(self):
        for inner,outer in SCENARIOS.values():
            for ki,ko in ((KI,KO),(F(1,5),F(3,10))):
                corners=[c-f+ko*o-ki*i for c,f,i,o in product(INITIAL,FIT_DROP,inner,outer)]
                self.assertEqual(envelope(INITIAL,FIT_DROP,inner,outer,ki,ko)[-1],
                                 (min(corners),max(corners)))

    def test_same_shared_increment_not_independent_box(self):
        temperatures=(F(0),F(10))
        _,box,p=envelope(INITIAL,FIT_DROP,temperatures,temperatures)
        self.assertEqual(box,(F(-12,5),F(12,5)))
        self.assertEqual(set(KO*t-KI*t for t in temperatures),{F(0)})
        self.assertNotEqual(p,(12,18))

    def test_outer_grows_clearance_inner_shrinks(self):
        self.assertEqual(envelope((20,20),(5,5),(10,10),(0,0))[-1],(F(63,5),)*2)
        self.assertEqual(envelope((20,20),(5,5),(0,0),(10,10))[-1],(F(87,5),)*2)

    def test_zero_boundary_no_strict_claim(self):
        for p in ((0,0),(-1,0),(0,4)):
            self.assertEqual(classify(p),"ZERO_NOT_EXCLUDED")

    def test_invalid_scope(self):
        for bad in ((20,19),(False,1),(0,float("nan"))):
            with self.assertRaises(ValueError):
                envelope(bad,FIT_DROP,*SCENARIOS["A"])
        with self.assertRaises(ValueError):
            envelope(INITIAL,(-2,3),*SCENARIOS["A"])


if __name__=="__main__":
    for name,(i,o) in SCENARIOS.items():
        m,t,p=envelope(INITIAL,FIT_DROP,i,o)
        print(name, "mounted/thermal/operating paper micrometers:", m,t,p,classify(p))
    unittest.main(verbosity=2)
