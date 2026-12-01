"""Synthetic scalar CARE; no hardware or external input."""
from math import exp, inf, sqrt
import unittest


def care(a, b, q, r, p):
    return 2*a*p-(b*b/r)*p*p+q


def candidates(a, b, q, r):
    if r <= 0 or q < 0:
        raise ValueError("require R positive and Q nonnegative")
    if b == 0:
        if a:
            return (-q/(2*a),)
        if q:
            return ()
        raise ValueError("every P solves this degenerate equation")
    g = b*b/r
    d = sqrt(a*a+g*q)
    return ((a+d)/g,) if d == 0 else ((a+d)/g,(a-d)/g)


def loop(a, b, r, p):
    k = b*p/r
    return k, a-b*k


def analytic_policy_cost(a, b, q, r, gain, x0=1):
    """Integral along x(t)=x0 exp((a-bK)t); infinity is not optimized here."""
    mode = a-b*gain
    c = (q+r*gain*gain)*x0*x0
    if c == 0:
        return 0.0
    if mode >= 0:
        return inf
    return c/(-2*mode)


def horizon_reference(h, terminal):
    """Exact finite horizon P for A=B=R=1, Q=3, nonnegative terminal."""
    if h < 0 or terminal < 0:
        raise ValueError("require nonnegative horizon and terminal")
    alpha=(terminal-3)/(terminal+1)*exp(-4*h)
    return (3+alpha)/(1-alpha)


def horizon_rk4(h, terminal, n):
    if n < 1:
        raise ValueError("positive integration steps required")
    p = terminal
    d = h/n
    for _ in range(n):
        k1=care(1,1,3,1,p)
        k2=care(1,1,3,1,p+d*k1/2)
        k3=care(1,1,3,1,p+d*k2/2)
        k4=care(1,1,3,1,p+d*k3)
        p+=d*(k1+2*k2+2*k3+k4)/6
    return p


class Checks(unittest.TestCase):
    def test_same_residual_opposite_closed_loop(self):
        roots = candidates(1,1,3,1)
        self.assertEqual(roots,(3,-1))
        self.assertEqual([care(1,1,3,1,p) for p in roots],[0,0])
        self.assertEqual([loop(1,1,1,p) for p in roots],[(3,-2),(-1,2)])

    def test_cost_independent_of_riccati_equation(self):
        self.assertEqual(analytic_policy_cost(1,1,3,1,3),3)
        self.assertEqual(analytic_policy_cost(1,1,3,1,-1),inf)
        for k in (1.01,1.1,1.5,2,3,4,20):
            j=analytic_policy_cost(1,1,3,1,k)
            self.assertAlmostEqual(j-3,(k-3)**2/(2*(k-1)),places=11)
            self.assertGreaterEqual(j,3)

    def test_finite_horizon_asymptote_from_both_sides(self):
        for s in (0,7):
            self.assertEqual(horizon_reference(0,s),s)
            self.assertLess(abs(horizon_reference(5,s)-3),1e-7)
            self.assertAlmostEqual(horizon_rk4(1,s,256),horizon_reference(1,s),places=7)
        self.assertLess(horizon_reference(1,0),3)
        self.assertGreater(horizon_reference(1,7),3)

    def test_undetectable_state_can_have_zero_cost_unstable_policy(self):
        self.assertEqual(candidates(1,1,0,1),(2,0))
        self.assertEqual(loop(1,1,1,2)[1],-1)
        self.assertEqual(loop(1,1,1,0)[1],1)
        self.assertEqual(analytic_policy_cost(1,1,0,1,0),0)
        self.assertEqual(analytic_policy_cost(1,1,0,1,2),2)

    def test_uncontrollable_mode_distinguishes_stabilizable(self):
        self.assertEqual(candidates(1,0,3,1),(-1.5,))
        self.assertEqual(loop(1,0,1,-1.5)[1],1)
        self.assertEqual(candidates(-1,0,3,1),(1.5,))
        self.assertEqual(loop(-1,0,1,1.5)[1],-1)

    def test_degenerate_and_invalid_inputs(self):
        self.assertEqual(candidates(0,1,0,1),(0,))
        self.assertEqual(loop(0,1,1,0)[1],0)
        self.assertEqual(candidates(0,0,1,1),())
        for args in ((0,0,0,1),(1,1,-1,1),(1,1,1,0)):
            with self.assertRaises(ValueError):
                candidates(*args)


if __name__ == "__main__":
    import sys
    if sys.argv[1:] == ["--demo"]:
        for p in candidates(1,1,3,1):
            gain, mode=loop(1,1,1,p)
            print("P",p,"residual",care(1,1,3,1,p),"K",gain,"closed-loop",mode,
                  "independent cost",analytic_policy_cost(1,1,3,1,gain))
        for h in (0,0.25,1,3,5):
            print("horizon",h, "P(h;S=0)",horizon_reference(h,0),"P(h;S=7)",horizon_reference(h,7))
    else:
        unittest.main()
