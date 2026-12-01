"""Inert 2-D paper paths. No real fit, limits, bending, or equipment."""
from fractions import Fraction as Q
import unittest


def sub(a,b):
    return tuple(x-y for x,y in zip(a,b))


def dot(a,b):
    return sum(x*y for x,y in zip(a,b))


def separation2(a,b,p):
    d=sub(b,a)
    u=sub(p,a)
    if not dot(d,d):
        raise ValueError("degenerate segment")
    t=max(0,min(1,Q(dot(u,d),dot(d,d))))
    r=tuple(x-t*y for x,y in zip(u,d))
    return dot(r,r)


def evidence(u, guide=False):
    if not -2 <= u <= 2:
        return "outside_geometric_interval", None
    rigid=separation2((0,0),(2,u),(1,0))
    points=((0,1),(1,2),(2,u+1)) if guide else ((0,1),(2,u+1))
    cable=min(separation2(a,b,(1,1)) for a,b in zip(points,points[1:]))
    return ("paper_overlap" if min(rigid,cable)<=Q(1,16) else "paper_clear",
            (rigid,cable))


class Checks(unittest.TestCase):
    def test_endpoints_are_not_sweep(self):
        for u in (-2,2):
            self.assertEqual(evidence(u),("paper_clear",(Q(1,2),Q(1,2))))
        self.assertEqual(evidence(0),("paper_overlap",(0,0)))

    def test_independent_parallel_projection(self):
        for u in (-2,-1,0,1,2):
            d=Q(u*u,4+u*u)
            self.assertEqual(evidence(u)[1],(d,d))

    def test_guide_separates_cable_not_rigid(self):
        self.assertEqual(evidence(0,True),("paper_overlap",(0,Q(1,2))))
        self.assertGreater(evidence(-2,True)[1][1],Q(1,16))

    def test_guide_analytic_lower_witness(self):
        for i in range(-20,21):
            u=Q(i,10)
            infinite_line=1/(1+(u-1)**2)
            claimed=min(Q(1,2),infinite_line)
            self.assertGreaterEqual(evidence(u,True)[1][1],claimed)
            self.assertGreaterEqual(claimed,Q(1,10))

    def test_interval_and_touch(self):
        self.assertEqual(evidence(3),("outside_geometric_interval",None))
        self.assertEqual(separation2((0,0),(2,0),(1,Q(1,4))),Q(1,16))

    def test_static_segment_outside_projection(self):
        self.assertEqual(separation2((0,0),(2,0),(-1,1)),2)
        with self.assertRaises(ValueError):
            separation2((0,0),(0,0),(1,1))


if __name__=="__main__":
    unittest.main(verbosity=2)
