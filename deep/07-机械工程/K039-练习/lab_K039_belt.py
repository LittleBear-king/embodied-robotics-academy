"""Synthetic open belt geometry. Not ratings or physical tension instructions."""
from math import asin, cos, hypot, isfinite, pi, sin
import unittest


def geometry(r, R, C):
    if not all(map(isfinite, (r,R,C))) or not 0 < r <= R or C <= r+R:
        raise ValueError("drawing has intersecting or invalid wheels")
    beta = asin((R-r)/C)
    return r/R, pi-2*beta, pi+2*beta, beta


def paper(r, R, C, torque, mean):
    if not all(map(isfinite, (torque, mean))) or mean < 0:
        raise ValueError("invalid synthetic force")
    ratio, small, large, beta = geometry(r,R,C)
    d = torque/r
    tight, slack = mean+abs(d)/2, mean-abs(d)/2
    if slack <= 0:
        raise ValueError("taut span premise unavailable")
    fx, fy = 2*mean*cos(beta), d*sin(beta)
    return ratio, small, large, tight, slack, fx, fy, hypot(fx,fy)


class Tests(unittest.TestCase):
    def test_wrap_ratio(self):
        a = paper(.01,.02,.06,.12,24)
        b = paper(.015,.03,.06,.12,24)
        self.assertEqual(a[0], b[0])
        self.assertLess(b[1], a[1])
        self.assertAlmostEqual(a[1] + a[2], 2*pi)
        self.assertAlmostEqual(b[1] + b[2], 2*pi)

    def test_independent_vector_witness(self):
        a = paper(.01,.02,.06,.12,24)
        bx, by = (35**.5/6), 1/6
        self.assertAlmostEqual(a[5], 30*bx + 18*bx)
        self.assertAlmostEqual(a[6], 30*by - 18*by)
        self.assertAlmostEqual(a[7]**2, 2244)
        self.assertAlmostEqual((a[3]-a[4])*.01, .12)

    def test_equal_radius(self):
        a = paper(.02,.02,.06,.12,24)
        self.assertEqual((a[0],a[1],a[2],a[5],a[6],a[7]),(1,pi,pi,48,0,48))

    def test_pretension_cost(self):
        lo,hi = [paper(.01,.02,.06,.12,m) for m in (16,24)]
        z = paper(.01,.02,.06,0,24)
        self.assertEqual(z[3:5], (24,24))
        self.assertGreater(hi[7],lo[7])
        self.assertGreater(z[7],0)

    def test_reverse(self):
        f = paper(.01,.02,.06,.12,24)
        b = paper(.01,.02,.06,-.12,24)
        self.assertEqual(f[5], b[5])
        self.assertEqual(f[6], -b[6])
        self.assertEqual(f[7], b[7])

    def test_reject_slack_and_geometry(self):
        for args in ((.01,.02,.06,.12,6), (.02,.04,.05,.12,24),
                     (.01,.02,.06,.12,-1), (.01,.02,.06,float("nan"),24)):
            with self.assertRaises(ValueError):
                paper(*args)


if __name__ == "__main__":
    unittest.main(verbosity=2)
