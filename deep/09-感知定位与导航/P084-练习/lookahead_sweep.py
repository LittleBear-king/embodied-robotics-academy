"""Synthetic geometric pursuit. No controller or navigation interfaces."""
from dataclasses import dataclass
from math import cos, hypot, sin
import sys
import unittest


@dataclass(frozen=True)
class Pose:
    x: float
    y: float
    yaw: float


def clamp(x, lo, hi):
    return max(lo, min(hi, x))


def project(x, y):
    a, b = clamp(x, 0, 4), clamp(y, 0, 4)
    d1, d2 = hypot(x-a, y), hypot(x-4, y-b)
    return (a, d1) if d1 <= d2 else (4+b, d2)


def path(s):
    return (s, 0.0) if s <= 4 else (4.0, s-4)


def curvature(p, target):
    dx, dy = target[0]-p.x, target[1]-p.y
    d2 = dx*dx + dy*dy
    if d2 <= 1e-16:
        raise ValueError("lookahead target coincides with position")
    return 2 * (-sin(p.yaw)*dx + cos(p.yaw)*dy)/d2


def integrate(p, k, ds):
    theta = p.yaw + k * ds
    if abs(k) < 1e-10:
        return Pose(p.x+ds*cos(p.yaw), p.y+ds*sin(p.yaw), theta)
    return Pose(p.x+(sin(theta)-sin(p.yaw))/k,
                p.y+(cos(p.yaw)-cos(theta))/k, theta)


def run(lookahead, dt=0.025, steps=1000):
    if lookahead <= 0 or not 0 < dt <= 0.1 or steps <= 0:
        raise ValueError("invalid synthetic simulation parameters")
    p, progress = Pose(0, -0.18, 0.12), 0
    errs, outside, flips, last_sign = [], 0, 0, 0
    for i in range(steps):
        s, err = project(p.x, p.y)
        progress = max(progress, s)
        errs.append(err)
        outside += err > 0.30
        if 0 <= p.x <= 2.8:
            sign = 1 if p.y > 0.002 else -1 if p.y < -0.002 else 0
            if sign:
                flips += bool(last_sign and sign != last_sign)
                last_sign = sign
        if hypot(p.x-4, p.y-4) <= 0.07:
            return True, max(errs), outside, flips, i
        target = path(min(8, progress+lookahead))
        k = clamp(curvature(p, target), -20, 20)
        p = integrate(p, k, min(0.65, 2 * hypot(p.x-4,p.y-4)) * dt)
    return False, max(errs), outside, flips, steps


class Test(unittest.TestCase):
    def test_geometry_and_projection_oracles(self):
        self.assertAlmostEqual(curvature(Pose(0,0,0),(2,1)), 0.4)
        self.assertAlmostEqual(curvature(Pose(0,0,0),(2,-1)), -0.4)
        self.assertEqual(project(2, -0.5), (2,0.5))
        self.assertEqual(project(3.75, 2), (6,0.25))

    def test_exact_single_arc(self):
        from math import pi
        p = integrate(Pose(0,0,0), 1, pi/2)
        self.assertAlmostEqual(p.x, 1)
        self.assertAlmostEqual(p.y, 1)
        self.assertAlmostEqual(p.yaw, pi/2)
        with self.assertRaises(ValueError):
            curvature(Pose(0,0,0),(0,0))

    def test_sweep_reports_distinct_failure_modes(self):
        small, medium, large = [run(s) for s in (0.015, 0.45, 1.65)]
        self.assertTrue(small[0] and medium[0] and large[0])
        self.assertEqual(medium[2], 0)
        self.assertGreater(large[2], 0)
        self.assertGreater(large[1], medium[1])
        self.assertGreater(small[3], medium[3])

    def test_steps_budget_not_arrival_and_delta_cross_check(self):
        self.assertFalse(run(0.45, steps=4)[0])
        self.assertTrue(run(0.45, dt=0.0125, steps=2000)[0])
        self.assertEqual(run(0.45, dt=0.0125, steps=2000)[2], 0)
        self.assertGreater(run(1.65, dt=0.0125, steps=2000)[2], 0)


if __name__ == "__main__":
    if sys.argv[1:] == ["--test"]:
        unittest.main(argv=[sys.argv[0]], verbosity=2)
    elif not sys.argv[1:]:
        for L in (0.015, 0.45, 1.65):
            print(L, run(L), "half-step", run(L, dt=0.0125, steps=2000))
    else:
        raise SystemExit("usage: lookahead_sweep.py [--test]")
