"""Dimensionless offline mapping only; no real commands or servo IDs."""
from fractions import Fraction as Q
import unittest


def model(raw, zero=120, sign=-1, step=Q(1,200)):
    if sign not in (-1,1) or step <= 0:
        raise ValueError("bad orientation or step")
    u=sign*step*(raw-zero)
    return u, 2*u/(1+u*u)


def marker(which,u):
    # C=(4,3) and D=(0,3) are fixed synthetic reference lines.
    if which=="parallel":
        return Q(4), 4*u
    if which=="perpendicular":
        return -3*u, Q(3)
    raise ValueError("unknown feature")


def compare(v,w):
    vx,vy=v; wx,wy=w
    if not (any(v) and any(w)):
        raise ValueError("undefined feature direction")
    return vx*wy-vy*wx, vx*wx+vy*wy


class Tests(unittest.TestCase):
    def test_zero_audits(self):
        a,b=model(120)
        self.assertEqual((a,b),(0,0))
        self.assertEqual(compare(marker("parallel",a),(4,0)),(0,16))
        self.assertEqual(compare(marker("perpendicular",b),(4,0)),(-12,0))

    def test_finite_sign_and_nonlinear(self):
        self.assertEqual(model(100),(Q(1,10),Q(20,101)))
        self.assertEqual(model(140),(Q(-1,10),Q(-20,101)))
        self.assertNotEqual(model(80)[1],2*model(100)[1])
        for r,s in ((100,1),(140,-1)):
            a,b=model(r)
            self.assertGreater(s*marker("parallel",a)[1],0)
            self.assertGreater(-s*marker("perpendicular",b)[0],0)

    def test_wrong_zero_wrong_sign(self):
        a,b=model(120,zero=0)
        self.assertNotEqual(compare(marker("parallel",a),(4,0))[0],0)
        self.assertNotEqual(compare(marker("perpendicular",b),(4,0))[1],0)
        rev=model(100,sign=1)
        self.assertLess(rev[0],0)

    def test_same_geometry_different_numeric_zero(self):
        for d in (-20,0,20):
            self.assertEqual(model(120+d),model(170+d,zero=170))

    def test_negative_inputs(self):
        with self.assertRaises(ValueError):
            compare((0,0),(1,0))
        with self.assertRaises(ValueError):
            model(120,sign=0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
