"""Synthetic LQG-style regulator comparison; no IO or devices."""
from fractions import Fraction as F
from math import exp, sqrt
import unittest

K=L=3


def matrix(gain):
    return ((F(1), -F(gain)*K), (F(L), F(1-K-L)))


def full_state_pole(gain):
    return 1-K*F(gain)


def trace_det(a):
    (w,x),(y,z)=a
    return w+z,w*z-x*y


def stable(a):
    tr,det=trace_det(a)
    return tr<0 and det>0


def poles_in_example(gain):
    tr,d=trace_det(matrix(gain))
    root=sqrt(float(tr*tr/4-d))
    return float(tr/2)+root,float(tr/2)-root


def step(a, s, h, force):
    def v(q):
        return (a[0][0]*q[0]+a[0][1]*q[1]+force,
                a[1][0]*q[0]+a[1][1]*q[1])
    def add(x,y,m):
        return tuple(a+m*b for a,b in zip(x,y))
    k1=v(s)
    k2=v(add(s,k1,h/2))
    k3=v(add(s,k2,h/2))
    k4=v(add(s,k3,h))
    return tuple(x+h*(p+2*q+2*r+t)/6 for x,p,q,r,t in zip(s,k1,k2,k3,k4))


def simulate(gain, initial=(1.,1.), t=20, dt=.01, pulse=False):
    a=matrix(gain)
    state=initial
    n=round(t/dt)
    for i in range(n):
        state=step(a,state,dt,float(pulse and i<round(1/dt)))
    return state


class Checks(unittest.TestCase):
    def test_design_and_nominal_separation(self):
        self.assertEqual(2*K-K*K+3,0)    # positive scalar control CARE root
        self.assertEqual(2*L-L*L+3,0)    # dual estimator covariance with V=1
        self.assertEqual(poles_in_example(1),(-2,-2))
        self.assertAlmostEqual(*simulate(1,t=2),12)
        self.assertAlmostEqual(simulate(1,t=2)[0],exp(-4),8)

    def test_gain_boundary_cross_check(self):
        for g, status in ((F(1,2),False),(F(5,9),False),(F(3,4),True),(F(1),True)):
            self.assertEqual(stable(matrix(g)),status)
        self.assertEqual(trace_det(matrix(F(5,9))),(-4,0))
        self.assertEqual(full_state_pole(F(1,2)),F(-1,2))
        self.assertGreater(poles_in_example(F(1,2))[0],0)

    def test_rk4_matches_independent_eigenmode(self):
        g=F(1,2)
        a,b=poles_in_example(g)
        # x'=1-3*g at x(0)=xhat(0)=1; solve x(t)=A exp(a*t)+B exp(b*t).
        coef=(float(full_state_pole(g))-b)/(a-b)
        oracle=coef*exp(a*20)+(1-coef)*exp(b*20)
        self.assertAlmostEqual(simulate(g)[0],oracle,8)
        self.assertGreater(oracle,5)
        self.assertLess(exp(float(full_state_pole(g))*20),0.00005)

    def test_nominal_additive_pulse_is_not_gain_uncertainty(self):
        self.assertGreater(simulate(1,t=1,pulse=True)[0],simulate(1,t=1)[0])
        self.assertLess(abs(simulate(1,t=15,pulse=True)[0]),1e-9)

    def test_nominal_error_dynamics_not_retained_under_mismatch(self):
        x,p=simulate(F(1,2),t=1)
        self.assertGreater(x-p,0)
        x,p=simulate(1,t=1)
        self.assertAlmostEqual(x-p,0,12)

if __name__=="__main__":
    import sys
    if sys.argv[1:]==["--demo"]:
        for g in (F(1), F(3,4), F(5,9), F(1,2), F(1,3)):
            print("gain scale",g,"full pole",full_state_pole(g),
                  "dynamic trace/det",trace_det(matrix(g)),"stable",stable(matrix(g)),
                  "x_full20",exp(float(full_state_pole(g))*20),"x_output20",simulate(g)[0])
    else:
        unittest.main()
