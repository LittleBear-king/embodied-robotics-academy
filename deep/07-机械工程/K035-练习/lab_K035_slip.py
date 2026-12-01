"""Synthetic single-interface friction screen, no fastener ratings or instructions."""
from fractions import Fraction as F
from itertools import product
import unittest


def interval(p):
    lo,hi=p
    if any(type(v) is not int and not isinstance(v,F) for v in (lo,hi)) or lo>hi:
        raise ValueError("ordered integer/Fraction teaching interval required")
    return F(lo),F(hi)


def friction_cap(normal, mu):
    n0,n1=interval(normal)
    if n0<0:
        raise ValueError("paper compressive normal load must be nonnegative")
    if mu is None:
        return (F(0), F(0)) if n1==0 else (F(0), None)
    m0,m1=interval(mu)
    if m0<0:
        raise ValueError("negative friction coefficient not represented")
    return n0*m0,n1*m1


def abs_bounds(signed):
    a,b=interval(signed)
    return (F(0) if a<=0<=b else min(abs(a),abs(b)), max(abs(a),abs(b)))


def assess(normal,mu,signed_shear):
    a,b=interval(signed_shear)
    demand=abs_bounds(signed_shear)
    required_reaction=(-b,-a) # what static single interface must supply if sticking
    cap=friction_cap(normal,mu)
    if cap[1] is None:
        status="NO_FINITE_COEFFICIENT_EVIDENCE"
    elif demand[0]>cap[1]:
        status="FRICTION_ONLY_EQUILIBRIUM_UNAVAILABLE"
    elif demand[1]<cap[0]:
        status="STRICTLY_WITHIN_PAPER_STATIC_BOUND"
    else:
        status="BOUNDARY_OR_OVERLAP_UNRESOLVED"
    return status,cap,demand,required_reaction


class Checks(unittest.TestCase):
    def test_compression_times_coefficient_extrema(self):
        N=(100,140); mu=(F(1,5),F(3,10))
        vals=[n*m for n,m in product(N,mu)]
        self.assertEqual(friction_cap(N,mu),(min(vals),max(vals)))
        self.assertEqual(friction_cap(N,mu),(20,42))

    def test_weak_overlap_and_overlimit_are_different(self):
        labels=[assess((100,140),(F(1,5),F(3,10)),v)[0]
                for v in ((10,15),(24,30),(-52,-48))]
        self.assertEqual(labels,["STRICTLY_WITHIN_PAPER_STATIC_BOUND",
            "BOUNDARY_OR_OVERLAP_UNRESOLVED","FRICTION_ONLY_EQUILIBRIUM_UNAVAILABLE"])

    def test_signed_force_not_just_magnitude(self):
        p=assess((100,140),(F(1,5),F(3,10)),(48,52))
        q=assess((100,140),(F(1,5),F(3,10)),(-52,-48))
        self.assertEqual(p[:3],q[:3])
        self.assertEqual(p[-1],(-52,-48))
        self.assertEqual(q[-1],(48,52))
        self.assertEqual(abs_bounds((-4,9)),(0,9))

    def test_unknown_friction_preserved_and_no_shear_conclusion(self):
        status,cap,d,r=assess((100,140),None,(-52,-48))
        self.assertEqual((status,cap,d,r),
                         ("NO_FINITE_COEFFICIENT_EVIDENCE",(0,None),(48,52),(48,52)))

    def test_excluded_compression_is_distinct_from_unknown_coefficient(self):
        self.assertEqual(friction_cap((0,0),None),(0,0))
        self.assertEqual(friction_cap((0,140),None),(0,None))
        self.assertEqual(assess((0,0),None,(1,1))[0],
                         "FRICTION_ONLY_EQUILIBRIUM_UNAVAILABLE")

    def test_boundary_is_not_strict(self):
        self.assertEqual(assess((100,100),(F(1,5),F(1,5)),(20,20))[0],
                         "BOUNDARY_OR_OVERLAP_UNRESOLVED")
        self.assertEqual(assess((100,100),(0,0),(0,0))[0],
                         "BOUNDARY_OR_OVERLAP_UNRESOLVED")

    def test_reject_invalid_paper_dimensions(self):
        for n,mu,load in (((-1,2),(.2,.3),(0,1)),((0,1),(-1,0),(0,1)),
                          ((0,1),(0,1),(3,2)),((True,2),(0,1),(1,2))):
            with self.assertRaises(ValueError):
                assess(n,mu,load)


if __name__=="__main__":
    for v,mu in (((10,15),(F(1,5),F(3,10))),((24,30),(F(1,5),F(3,10))),
                 ((-52,-48),(F(1,5),F(3,10))),((-52,-48),None)):
        print("SYNTHETIC",v,assess((100,140),mu,v))
    print("Post-slip shank load, damage, and all real assembly settings are NOT MODELED.")
    unittest.main(verbosity=2)
