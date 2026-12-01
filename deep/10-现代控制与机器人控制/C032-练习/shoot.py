"""Offline normal PMP example, no external IO or devices."""
from math import cosh, sinh
import unittest

T, X0, W = 1.0, 1.0, 2.0


def analytic_initial(weight=W):
    return X0 * (sinh(T) + weight*cosh(T))/(cosh(T) + weight*sinh(T))


def exact_at(t, p0):
    return X0*cosh(t) - p0*sinh(t), p0*cosh(t) - X0*sinh(t)


def midpoint(p0, n):
    if type(n) is not int or n < 1:
        raise ValueError("positive integer steps required")
    h = T/n
    a = h/2
    x, p = X0, p0
    path = [(x,p)]
    # (I-h A/2)y_next = (I+h A/2)y, A=[[0,-1],[-1,0]].
    for _ in range(n):
        x, p = ((1+a*a)*x - 2*a*p)/(1-a*a), ((1+a*a)*p - 2*a*x)/(1-a*a)
        path.append((x,p))
    return path


def residual(p0, n, weight=W):
    x, p = midpoint(p0, n)[-1]
    return p-weight*x


def shoot(n, weight=W, lo=0.0, hi=2.0):
    if lo >= hi or residual(lo,n,weight) * residual(hi,n,weight) > 0:
        raise ValueError("bad root bracket")
    if residual(lo,n,weight) == 0:
        return lo
    if residual(hi,n,weight) == 0:
        return hi
    for _ in range(45):
        mid = (lo+hi)/2
        if residual(lo,n,weight) * residual(mid,n,weight) <= 0:
            hi = mid
        else:
            lo = mid
    return (lo+hi)/2


def nonconvex_cost_constant(a):
    # x(0)=0; u=a; terminal phi(x)=-x²+x⁴/4.
    return -a*a/2 + a**4/4


class Checks(unittest.TestCase):
    def test_analytic_root_and_canonical_invariant(self):
        p0 = analytic_initial()
        x, p = exact_at(T,p0)
        self.assertAlmostEqual(p, W*x, 12)
        self.assertAlmostEqual(x*x-p*p, X0*X0-p0*p0, 12)
        self.assertAlmostEqual(p0/2, (p*x + p0*X0) / 2 - W*x*x/2, 12)

    def test_shooting_converges_second_order(self):
        errors = []
        for n in (8,16,32):
            p0 = shoot(n)
            errors.append(abs(p0-analytic_initial()))
            self.assertLess(abs(residual(p0,n)),1e-11)
        for a,b in zip(errors,errors[1:]):
            self.assertTrue(3.8 < a/b < 4.2)

    def test_midpoint_preserves_quadratic_hamiltonian(self):
        p0 = shoot(24)
        for x,p in midpoint(p0,24):
            self.assertAlmostEqual(x*x-p*p, X0*X0-p0*p0, 12)

    def test_wrong_terminal_is_different_problem(self):
        p0_bad = shoot(32, 0.0)
        self.assertLess(abs(residual(p0_bad,32,0.0)),1e-11)
        self.assertGreater(abs(residual(p0_bad,32,W)),1.0)
        self.assertAlmostEqual(p0_bad, analytic_initial(0), 4)

    def test_bracket_refusal(self):
        with self.assertRaises(ValueError):
            shoot(8, W, -3, -1)

    def test_pmp_necessary_not_sufficient(self):
        # At x=u=p=0 all normal PMP conditions hold, yet a=1 costs less.
        self.assertEqual(nonconvex_cost_constant(0), 0)
        for a in (-1,1):
            self.assertEqual(nonconvex_cost_constant(a), -0.25)
        self.assertLess(nonconvex_cost_constant(0.1), 0)


if __name__ == "__main__":
    import sys
    if sys.argv[1:] == ["--demo"]:
        pexact = analytic_initial()
        print("analytic p0, objective:", pexact, pexact*X0/2)
        for n in (8,16,32,64):
            p0 = shoot(n)
            print(n, "p0", p0, "shoot residual", residual(p0,n),
                  "analytic p0 error", abs(p0-pexact))
        p0 = shoot(32,0.0)
        print("wrong boundary p0", p0, "wrong residual", residual(p0,32,0.0),
              "correct residual for same path", residual(p0,32,W))
        print("stationary nonconvex costs:", [nonconvex_cost_constant(a) for a in (-1,0,1)])
    else:
        unittest.main()
