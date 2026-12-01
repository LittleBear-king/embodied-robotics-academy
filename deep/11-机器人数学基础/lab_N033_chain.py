"""Two-stage synthetic calibration, exact rational arithmetic."""
from fractions import Fraction as Q
import unittest


X0=Q(1)
U0=Q(7,2)
Y0=Q(297,16)
D=Q(57,4)


def front(x):
    x=Q(x)
    if not Q(1,2)<=x<=Q(3,2):
        raise ValueError("front domain")
    return 1+2*x+x*x/2


def rear(u):
    u=Q(u)
    if not 3<=u<=4:
        raise ValueError("rear domain")
    return 5+3*u+u*u/4


def composite(x):
    return rear(front(x))


def front_prime(x):
    front(x)
    return 2+x


def rear_prime(u):
    rear(u)
    return 3+u/2


def chain(x):
    u=front(x)
    return rear_prime(u)*front_prime(x)


def cd(f,x,h):
    return (f(x+h)-f(x-h))/(2*h)


class Lab(unittest.TestCase):
    def test_working_points_and_exact_chain(self):
        self.assertEqual((front(X0),rear(U0),composite(X0)),(U0,Y0,Y0))
        self.assertEqual((front_prime(X0),rear_prime(U0)),(3,Q(19,4)))
        self.assertEqual(chain(X0),D)

    def test_independent_direct_input_difference(self):
        for h in (Q(1,8),Q(1,32),Q(1,64)):
            a=cd(composite,X0,h)
            self.assertEqual(a,D+Q(3,4)*h*h)
            self.assertEqual((4*cd(composite,X0,h/2)-a)/3,D)
            # These are distinct perturbations in the two spaces.
            self.assertEqual(front(X0+h)-front(X0),3*h+h*h/2)
            self.assertNotEqual(front(X0+h)-front(X0),h)

    def test_exact_finite_residual_both_sides(self):
        for h in (Q(1,8),Q(-1,8),Q(1,32),Q(-1,32)):
            r=composite(X0+h)-Y0-D*h
            self.assertEqual(r,Q(37,8)*h*h+Q(3,4)*h**3+h**4/16)
            self.assertLessEqual(abs(r),5*h*h)

    def test_bad_shortcuts_are_numerically_legal_but_wrong(self):
        leaving_front_out=rear_prime(U0)
        slope_sum=front_prime(X0)+rear_prime(U0)
        # A bare polynomial ignores the rear-domain guard as well as units.
        wrong_point=(3+X0/2)*front_prime(X0)
        stale_front_point=rear_prime(U0)*front_prime(Q(1,2))
        self.assertEqual((leaving_front_out,slope_sum,wrong_point,stale_front_point),
                         (Q(19,4),Q(31,4),Q(21,2),Q(95,8)))
        self.assertTrue(all(v!=D for v in (leaving_front_out,slope_sum,wrong_point,stale_front_point)))
        with self.assertRaisesRegex(ValueError,"rear"):
            rear_prime(X0)

    def test_joined_domain_not_just_front_range(self):
        for h in (Q(1,8),Q(-1,8)):
            self.assertTrue(3<=front(X0+h)<=4)
            self.assertEqual(composite(X0+h),rear(front(X0+h)))
        for h in (Q(1,4),Q(-1,4)):
            front(X0+h)
            with self.assertRaisesRegex(ValueError,"rear"):
                composite(X0+h)

    def test_units_middle_cancels_output_and_input_separate(self):
        # New units: mV, mrad, um instead of V, rad, mm.
        front_m=lambda v:1000*front(Q(v)/1000)
        rear_m=lambda a:1000*rear(Q(a)/1000)
        whole=lambda v:rear_m(front_m(v))
        self.assertEqual(front_m(1000),3500)
        self.assertEqual(cd(front_m,Q(1000),Q(1)),front_prime(X0))
        self.assertEqual(cd(rear_m,Q(3500),Q(1)),rear_prime(U0))
        self.assertEqual(cd(whole,Q(1000),Q(1)),cd(composite,X0,Q(1,1000)))
        middle_only=lambda x:rear_m(front_m(1000*x))/1000
        self.assertEqual(cd(middle_only,X0,Q(1,64)),cd(composite,X0,Q(1,64)))


if __name__=="__main__":
    print("synthetic x/u/y",X0,U0,Y0,"stage derivatives",
          front_prime(X0),rear_prime(U0),"chain",chain(X0),
          "central at h=1/8",cd(composite,X0,Q(1,8)),flush=True)
    unittest.main(verbosity=2)
