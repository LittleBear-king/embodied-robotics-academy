"""Synthetic offline negative feedback; no dependencies beyond standard library."""
import math
import sys
import unittest


def common_returns(w):
    s=1j*w
    g=1/(1+s)
    k=2
    sensitivity=1/(1+k*g)
    return (k*sensitivity*.2/(1+s), (k*g*sensitivity)*.9)


def roots_positive_static(delta):
    # Independently expanded denominator of loop with G = 1/(s+1)+.8*delta.
    denom=1+1.6*delta
    if abs(denom)<1e-13:
        raise ValueError("not well posed")
    return -(3+1.6*delta)/denom


def impulse(t):
    return (1-2*t)*math.exp(-t)


def midpoint_impulse_l1(tstop=25,n=50000):
    dt=tstop/n
    return dt*math.fsum(abs(impulse((i+.5)*dt)) for i in range(n))


class Certificates(unittest.TestCase):
    def test_return_maps_factored_and_dc_suprema(self):
        for w in (0,.1,1,13,1e4):
            a,m=common_returns(w)
            self.assertAlmostEqual(a,.4/(3+1j*w))
            self.assertAlmostEqual(m,1.8/(3+1j*w))
            self.assertLessEqual(abs(a),.4/3+1e-15)
            self.assertLessEqual(abs(m),.6+1e-15)
        self.assertEqual(abs(common_returns(0)[1]),.6)

    def test_noncertificate_does_not_mean_instability(self):
        for delta in (0,.1,.5,1):
            self.assertLess(roots_positive_static(delta),0)
            self.assertGreater(1+1.6*delta,0)
        self.assertGreater(roots_positive_static(-1),0)
        with self.assertRaisesRegex(ValueError,"not well posed"):
            roots_positive_static(-.625)

    def test_distinct_operator_norm_witness(self):
        for w in (0,.2,.5,1,10):
            s=1j*w
            self.assertAlmostEqual(abs((s-1)/(s+1)**2),1/math.hypot(1,w))
        l1=4*math.exp(-.5)-1
        self.assertAlmostEqual(midpoint_impulse_l1(),l1,places=6)
        self.assertLess(.8,1)
        self.assertGreater(.8*l1,1)

    def test_series_tail_independent_closed_inverse(self):
        z=.6j
        n=20
        truncated=sum((-z)**k for k in range(n+1))
        exact=1/(1+z)
        self.assertLessEqual(abs(exact-truncated),
                             abs(z)**(n+1)/(1-abs(z)))

    def test_equality_failure(self):
        # M=1/(s+1); error feedback -Delta*M. Delta=-1 has norm one.
        self.assertEqual(-1-(-1),0)
        self.assertLess(-1-(-.999),0)
        self.assertGreater(-1-(-1.001),0)


if __name__=="__main__":
    if sys.argv[1:]==["--demo"]:
        print("weighted DC suprema",*(abs(x) for x in common_returns(0)))
        print("peak-operator estimate",.8*midpoint_impulse_l1())
        for delta in (0,.25,1,-1):
            print(delta,roots_positive_static(delta))
    else:
        unittest.main()
