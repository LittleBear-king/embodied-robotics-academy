"""Single-variable synthetic calibration: exact local derivative receipts."""
from fractions import Fraction as Q
import unittest


X0 = Q(1)
RADIUS = Q(1,4)
BUDGET = Q(1,100)
M = Q(23,4)


def f(x):
    x=Q(x)
    if abs(x-X0)>RADIUS:
        raise ValueError("outside declared synthetic calibration interval")
    return 5+4*x+x*x+x**3/2


def tangent(h):
    return Q(21,2)+Q(15,2)*h


def err(h):
    return f(X0+h)-tangent(h)


def bound(h):
    h=Q(h)
    if abs(h)>RADIUS:
        raise ValueError("outside certified model interval")
    return M*h*h/2


def forward(g,x,h):
    return (g(x+h)-g(x))/h


def centered(g,x,h):
    return (g(x+h)-g(x-h))/(2*h)


def hard(q):
    return 12*max(Q(0),q)


class Lab(unittest.TestCase):
    def test_origin_derivative_and_exact_remainder(self):
        self.assertEqual(f(X0),Q(21,2))
        for h in (Q(-1,4),Q(-1,8),Q(1,16),Q(1,4)):
            self.assertEqual(err(h),h*h*(5+h)/2)
            self.assertEqual(forward(f,X0,h),Q(15,2)+h*(5+h)/2)
        self.assertEqual(err(Q(1,4)),Q(21,128))
        self.assertEqual(err(Q(-1,4)),Q(19,128))

    def test_analytic_and_centered_independent_route(self):
        for h in (Q(1,4),Q(1,10),Q(1,20)):
            self.assertEqual(centered(f,X0,h),Q(15,2)+h*h/2)
            self.assertEqual((4*centered(f,X0,h/2)-centered(f,X0,h))/3,Q(15,2))

    def test_uniform_bound_and_two_distinct_radius_claims(self):
        for i in range(-20,21):
            h=Q(i,80)
            self.assertLessEqual(abs(err(h)),bound(h))
        self.assertEqual(bound(Q(1,20)),Q(23,3200))
        self.assertLess(bound(Q(1,20)),BUDGET)
        self.assertGreater(bound(Q(1,16)),BUDGET)
        self.assertLess(err(Q(1,16)),BUDGET)

    def test_outside_model_is_not_a_budget_failure(self):
        for h in (Q(-1,3),Q(1,3)):
            with self.assertRaisesRegex(ValueError,"outside"):
                f(X0+h)
            with self.assertRaisesRegex(ValueError,"outside"):
                bound(h)

    def test_kink_and_domain_restricted_derivative(self):
        for h in (Q(1,8),Q(1,32)):
            self.assertEqual((forward(hard,0,-h),forward(hard,0,h)),(0,12))
            self.assertEqual(centered(hard,0,h),6)
            for a in (0,6,12):
                self.assertGreaterEqual(max(abs(hard(h)-a*h),abs(hard(-h)+a*h)),6*h)
            self.assertEqual(forward(lambda gap:hard(-gap),0,h),0)

    def test_units_separate_input_and_output_scale(self):
        h=Q(1,20)
        # Input mm -> cm, output mm -> um.
        g=lambda z: 1000*f(10*z)
        z0=X0/10
        hz=h/10
        self.assertEqual(centered(g,z0,hz),10000*centered(f,X0,h))
        scaled_tangent=1000*tangent(h)
        self.assertEqual(g(z0+hz)-scaled_tangent,1000*err(h))


if __name__=="__main__":
    print("synthetic only: f0",f(X0),"slope",Q(15,2),
          "quarter-step residuals",err(Q(-1,4)),err(Q(1,4)),
          "budget-bound at radius 1/20",bound(Q(1,20)),flush=True)
    unittest.main(verbosity=2)
