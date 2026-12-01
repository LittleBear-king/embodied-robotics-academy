"""Toy scalar contact branches, exact rational arithmetic, offline."""
from fractions import Fraction as Q
import unittest


K, EPS, PRELOAD = Q(12), Q(1,4), Q(3)


def hard(q):
    return K*max(Q(0),q)


def smooth(q):
    q=Q(q)
    if q<=0:
        return Q(0)
    if q>=EPS:
        return K*q
    return K*(2*q*q/EPS-q*q*q/(EPS*EPS))


def smooth_prime(q):
    q=Q(q)
    if q<=0:
        return Q(0)
    if q>=EPS:
        return K
    return K*(4*q/EPS-3*q*q/(EPS*EPS))


def switched(q):
    return Q(0) if q<0 else PRELOAD+K*q


def wrong_point(q):
    return hard(q) if q else PRELOAD


def quotient(f,point,h):
    if not h:
        raise ValueError("nonzero step required")
    return (f(point+h)-f(point))/h


class Lab(unittest.TestCase):
    def test_closed_contact_sequence_and_threshold_value(self):
        for n in (2,8,32):
            h=Q(1,n)
            self.assertEqual((hard(-h),hard(0),hard(h)),(0,0,K*h))
            self.assertEqual(K*h,abs(hard(h)-hard(0)))

    def test_distinct_one_sided_derivatives_centered_is_not_either(self):
        for h in (Q(1,16),Q(1,128)):
            self.assertEqual((quotient(hard,0,-h),quotient(hard,0,h)),(0,K))
            self.assertEqual((hard(h)-hard(-h))/(2*h),K/2)

    def test_jump_and_removable_point_differ(self):
        for h in (Q(1,16),Q(1,128)):
            self.assertEqual((switched(-h),switched(h)-K*h),(0,PRELOAD))
            self.assertEqual((wrong_point(-h),wrong_point(h)-K*h),(0,0))
        self.assertEqual((switched(0),wrong_point(0)),(PRELOAD,PRELOAD))

    def test_cubic_match_and_model_difference(self):
        self.assertEqual((smooth(0),smooth_prime(0),smooth(EPS),smooth_prime(EPS)),
                         (0,0,K*EPS,K))
        self.assertEqual((smooth(EPS/2),hard(EPS/2)),(Q(9,8),Q(3,2)))
        h=EPS/8
        self.assertEqual(quotient(smooth,0,h),K*(2*h/EPS-(h/EPS)**2))
        self.assertLess(abs(quotient(smooth,0,h/2)),abs(quotient(smooth,0,h)))
        self.assertEqual(smooth_prime(EPS-h),K*(1+2*h/EPS-3*(h/EPS)**2))
        self.assertEqual((smooth(EPS+h),smooth_prime(EPS+h)),(K*(EPS+h),K))

    def test_path_reachability_and_touch_without_crossing(self):
        h=Q(1,8)
        for t in (-h,h):
            self.assertEqual(hard(-t*t),0)
            self.assertEqual(switched(-t*t),0)
            self.assertEqual(switched(t*t),PRELOAD+K*t*t)
        self.assertEqual(switched(-Q(0)**2),PRELOAD)
        self.assertEqual(quotient(lambda t:hard(t*t),0,h),K*h)
        self.assertEqual(quotient(lambda t:hard(t*t),0,-h),-K*h)

    def test_gap_sign_and_domain_endpoints(self):
        self.assertEqual(hard(Q(-1,8)),0)
        self.assertEqual(hard(Q(1,8)),Q(3,2))
        # At a physical endpoint only inward steps may be valid.
        admissible=[h for h in (Q(-1,8),Q(1,8)) if -h >= 0]
        self.assertEqual(admissible,[Q(-1,8)])
        self.assertEqual(quotient(hard,0,admissible[0]),0)
        self.assertEqual([quotient(lambda g:hard(-g),0,h)
                          for h in (Q(1,8),Q(1,16))],[0,0])


if __name__=="__main__":
    print("synthetic only: hard branches 0 and",K,
          "centered",K/2,"cubic midpoint",smooth(EPS/2),
          "jump limits",(0,PRELOAD),flush=True)
    unittest.main(verbosity=2)
