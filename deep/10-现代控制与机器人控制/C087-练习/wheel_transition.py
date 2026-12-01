"""Offline synthetic planar wheel transitions. Run -v or --demo."""
from dataclasses import dataclass, replace
from math import copysign, sqrt
import sys
import unittest


@dataclass(frozen=True)
class Model:
    m: float = 5
    i: float = .05
    r: float = .1
    mu: float = .4
    g: float = 10

    @property
    def w(self):
        return 1 / self.m + self.r**2 / self.i


@dataclass(frozen=True)
class State:
    z: float
    vx: float
    vz: float
    omega: float

    def slip(self, p):
        return self.vx - p.r * self.omega

    def energy(self, p):
        return (p.m * (self.vx**2 + self.vz**2) + p.i * self.omega**2) / 2


def impact(p, s, tol=1e-9):
    if abs(s.z - p.r) > tol or s.vz >= -tol:
        raise ValueError("not a closing wheel guard")
    normal = -p.m * s.vz
    desire = -s.slip(p) / p.w
    cap = p.mu * normal
    tangent = max(-cap, min(cap, desire))
    mode = "roll" if abs(desire) <= cap else "slide"
    out = replace(s, vx=s.vx+tangent/p.m, vz=0,
                  omega=s.omega-p.r*tangent/p.i)
    return mode, out, normal, tangent


def ground_candidate(p, fx, torque, upward=0):
    normal = p.m * p.g-upward
    if normal <= 0:
        return "release", normal, None, None
    tangent = -(fx/p.m-p.r*torque/p.i)/p.w
    if abs(tangent) > p.mu*normal:
        return "roll-infeasible", normal, tangent, None
    return "roll", normal, tangent, (fx+tangent)/p.m


def touchdown(p, s):
    if s.z < p.r:
        raise ValueError("penetrating initial condition")
    d = s.z-p.r
    root = sqrt(s.vz**2+2*p.g*d)
    if s.vz < 0 and d > 0:
        t = 2*d/(root-s.vz)
    else:
        t = (s.vz+root)/p.g
    return t, replace(s, z=p.r, vz=-root)


class Tests(unittest.TestCase):
    def test_ground_roll_independent_elimination(self):
        p = Model()
        mode, normal, tangent, acc = ground_candidate(p, fx=0, torque=1)
        self.assertEqual(mode, "roll")
        self.assertEqual(normal, 50)
        self.assertAlmostEqual(acc, (1/p.r)/(p.m+p.i/p.r**2))
        self.assertAlmostEqual(tangent, 5)

    def test_low_friction_stays_sliding(self):
        p, s = Model(mu=.2), State(.1, 1, -1, 0)
        mode, v, pn, pt = impact(p, s)
        self.assertEqual((mode, pn, pt), ("slide", 5, -1))
        self.assertAlmostEqual(v.slip(p), .6)
        self.assertAlmostEqual(v.energy(p)-s.energy(p), -3.3)
        self.assertAlmostEqual(v.omega, 2)

    def test_stick_balance_cross_check(self):
        p, s = Model(mu=.6), State(.1, 1, -1, 0)
        mode, v, pn, pt = impact(p, s)
        self.assertEqual((mode, pn), ("roll", 5))
        self.assertAlmostEqual(pt, -2.5)
        angular = p.r*p.m*s.vx+p.i*s.omega
        self.assertAlmostEqual(v.omega, angular/(p.i+p.m*p.r**2))
        self.assertAlmostEqual(v.slip(p), 0)
        self.assertAlmostEqual(v.energy(p)-s.energy(p), -3.75)

    def test_opposite_slips_and_energy(self):
        for vx in (-2, -.25, 0, .25, 2):
            p, s = Model(), State(.1, vx, -.8, .4)
            _, v, pn, pt = impact(p, s)
            self.assertLessEqual(abs(pt), p.mu*pn)
            self.assertLessEqual(pt*s.slip(p), 1e-15)
            self.assertLessEqual(abs(v.slip(p)), abs(s.slip(p))+1e-12)
            self.assertAlmostEqual(v.energy(p)-s.energy(p),
                                   .5*((v.vz+s.vz)*pn +
                                       (v.slip(p)+s.slip(p))*pt))

    def test_guard_localization_and_release(self):
        p = Model()
        with self.assertRaises(ValueError):
            impact(p, State(.101, 1, -.1, 0))
        with self.assertRaises(ValueError):
            impact(p, State(.1, 1, .1, 0))
        t, before = touchdown(p, State(.3, 1, .5, 0))
        self.assertAlmostEqual(.3+.5*t-p.g*t*t/2, p.r)
        self.assertLess(before.vz, 0)
        self.assertEqual(ground_candidate(p, 0, 0, 51)[0], "release")
        self.assertEqual(ground_candidate(p, 0, 10)[0], "roll-infeasible")


if __name__ == "__main__":
    if "--demo" in sys.argv:
        before = State(.1, 1, -1, 0)
        for mu in (.2, .5, .6):
            model = Model(mu=mu)
            mode, after, pn, pt = impact(model, before)
            print(f"{mu=:.2f}, {mode=}, {pn=:.3f}, {pt=:.3f}, "
                  f"slip={after.slip(model):.3f}, "
                  f"delta={after.energy(model)-before.energy(model):.3f}")
    else:
        unittest.main()
