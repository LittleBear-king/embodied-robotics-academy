"""Rational bounds for a toy small-angle approximation; no devices."""
from fractions import Fraction as Q
from math import factorial
import unittest


L=Q(120)
R=Q(1,4)
ETA=Q(1,100)


def demand(q):
    q=Q(q)
    if abs(q)>R:
        raise ValueError("outside declared synthetic angle domain")
    return q


def sine_enclosure(q):
    q=demand(q)
    # On [0,1/4], alternating terms decreasing: P7 <= sin <= P9.
    if q<0:
        a,b=sine_enclosure(-q)
        return -b,-a
    p7=sum((-1)**k*q**(2*k+1)/factorial(2*k+1) for k in range(4))
    return p7,p7+q**9/factorial(9)


def linear(q):
    return L*demand(q)


def cubic(q):
    q=demand(q)
    return L*(q-q**3/6)


def errors(q,method):
    a,b=sine_enclosure(q)
    pred=method(q)
    return L*a-pred,L*b-pred


def bounds(radius):
    r=demand(radius)
    if r<0:
        raise ValueError("radius must be nonnegative")
    # |sin theta|<=r; classic degree-one bound, tighter symmetry, degree-three.
    return L*r**3/2,L*r**3/6,L*r**5/120


class Lab(unittest.TestCase):
    def test_odd_enclosure_and_exact_zero(self):
        q=Q(1,20)
        a,b=sine_enclosure(q)
        self.assertEqual(sine_enclosure(-q),(-b,-a))
        self.assertEqual(sine_enclosure(0),(0,0))
        self.assertEqual(b-a,q**9/factorial(9))

    def test_independent_interval_checks_second_and_third_bounds(self):
        for i in range(-20,21):
            q=Q(i,80)
            generic,sharp,third=bounds(abs(q))
            self.assertLessEqual(sharp,generic)
            self.assertTrue(all(abs(e)<=sharp for e in errors(q,linear)))
            self.assertTrue(all(abs(e)<=third for e in errors(q,cubic)))
        self.assertEqual(bounds(Q(1,20)),(Q(3,400),Q(1,400),Q(1,3200000)))

    def test_budget_fail_is_not_just_loose_bound(self):
        a,b=errors(Q(1,10),linear)
        self.assertLess(a,b)
        self.assertLess(b,-ETA)
        self.assertLess(bounds(Q(1,20))[1],ETA)
        self.assertEqual(bounds(R)[2],Q(1,1024))
        self.assertLess(bounds(R)[2],ETA)

    def test_unit_conversion_mrad_must_change_input_scale(self):
        q_mrad=Q(50)
        q=q_mrad/1000
        self.assertEqual(linear(q),6)
        self.assertEqual(linear(q),L*q_mrad/1000)
        self.assertNotEqual(L*q_mrad,linear(q))
        with self.assertRaisesRegex(ValueError,"domain"):
            linear(q_mrad)

    def test_separate_measurement_budget(self):
        err_input=Q(1,20000)
        total=bounds(Q(1,20))[1]+L*err_input
        self.assertEqual(total,Q(17,2000))
        self.assertLess(total,ETA)
        self.assertGreater(bounds(Q(1,20))[0]+L*err_input,ETA)

    def test_outside_certified_radius_and_even_order_remainder(self):
        self.assertEqual(cubic(Q(1,12)),L*(Q(1,12)-Q(1,12)**3/6))
        for func in (linear,cubic,sine_enclosure,bounds):
            with self.assertRaisesRegex(ValueError,"domain"):
                func(Q(1,3))
        with self.assertRaises(ValueError):
            bounds(Q(-1,8))


if __name__=="__main__":
    print("synthetic 120 mm lever only",
          "h=.05 rad bounds",bounds(Q(1,20)),"h=.25 rad cubic",bounds(R)[2],
          "linear actual-error enclosure at .1 rad",errors(Q(1,10),linear),flush=True)
    unittest.main(verbosity=2)
