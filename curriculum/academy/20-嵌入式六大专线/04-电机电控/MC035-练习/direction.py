"""Synthetic plane geometry only; no files, interfaces, or measurements."""
from fractions import Fraction as F
from itertools import product
from math import asin, degrees, hypot, radians, sin
import unittest


def sign(v):
    return (v > 0) - (v < 0)


def possible_projection(x, y, eps, u, v):
    vals = (x, y, eps, u, v)
    if any(type(z) not in (int,F) for z in vals) or eps < 0 or u == v == 0:
        raise ValueError("rational geometry")
    dot = x*u+y*v
    width2 = eps*eps*(u*u+v*v)
    if width2 == 0:
        return frozenset((sign(dot),))
    distance2 = dot*dot
    if distance2 > width2:
        return frozenset((sign(dot),))
    if distance2 == width2:
        return frozenset((0,sign(dot)))
    return frozenset((-1,0,1))


def angular_bound(x,y,eps):
    if eps < 0:
        raise ValueError("negative radius")
    r = hypot(x,y)
    # The return is withheld whenever the input disk can contain zero.
    return None if r <= eps else degrees(asin(eps/r))


class Lab(unittest.TestCase):
    def test_gold(self):
        self.assertEqual(possible_projection(F(1,10),1,F(1,5),1,0),{-1,0,1})
        self.assertEqual(possible_projection(F(1,5),1,F(1,5),1,0),{0,1})
        self.assertEqual(possible_projection(F(3,10),1,F(1,5),1,0),{1})
        self.assertEqual(possible_projection(-2,1,2,1,0),{-1,0})
        self.assertEqual(possible_projection(0,0,0,1,0),{0})
        self.assertIsNone(angular_bound(1,0,1))
        self.assertIsNone(angular_bound(0,0,0))
        self.assertAlmostEqual(angular_bound(2,0,1),30)
        for args in ((1,1,-1,1,0),(1,1,0,0,0),(True,1,0,1,0),
                     (1,1,0.2,1,0)):
            with self.assertRaises(ValueError):
                possible_projection(*args)

    def test_exact_distance_oracle(self):
        n=0
        for x,y,e,(u,v) in product(range(-4,5),range(-4,5),range(4),
                                   ((1,0),(0,1),(3,4),(-5,12),(0,-2))):
            # The chosen axes have rational norms. Evaluate both support points.
            L = {(1,0):1,(0,1):1,(3,4):5,(-5,12):13,(0,-2):2}[u,v]
            endpoints = []
            for scalar in (-e,e):
                px,py = x+F(scalar*u,L),y+F(scalar*v,L)
                endpoints.append(px*u+py*v)
            lo,hi = endpoints
            wanted = ({-1} if lo < 0 else set()) | ({0} if lo <= 0 <= hi else set())
            if hi > 0:
                wanted.add(1)
            self.assertEqual(possible_projection(x,y,e,u,v),wanted)
            n+=1
        self.assertEqual(n,1620)

    def test_tangent_converse(self):
        n=0
        for r,e in product(range(1,16),range(16)):
            angle=angular_bound(r,0,e)
            if e >= r:
                self.assertIsNone(angle)
            else:
                self.assertAlmostEqual(r*sin(radians(angle)), e)
            n+=1
        self.assertEqual(n,240)


if __name__ == "__main__":
    unittest.main()
