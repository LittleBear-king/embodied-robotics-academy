"""Constant-height LIPM capture and synthetic feasibility counterexamples."""
from math import sqrt, cosh, sinh, log, exp, isfinite
import sys
import unittest


def rate(g,h):
    if not all(isfinite(x) and x>0 for x in (g,h)):
        raise ValueError("positive finite gravity and constant height")
    return sqrt(g/h)


def coordinates(x,v,omega):
    return x+v/omega,x-v/omega


def exact(x,v,p,t,omega):
    d=x-p
    c,s=cosh(omega*t),sinh(omega*t)
    return p+d*c+v*s/omega,omega*d*s+v*c


def margin(x,p,h,mu):
    return mu-abs(x-p)/h


def gain_with_height(g,z,zdd):
    return (g+zdd)/z


class Evidence(unittest.TestCase):
    def test_capture_removes_growing_mode_and_halves_stable_mode(self):
        om=rate(10.,.4)
        x,v=.03,.35
        p,_=coordinates(x,v,om)
        self.assertAlmostEqual(p,.1)
        xx,vv=exact(x,v,p,log(2)/om,om)
        self.assertAlmostEqual(xx,.065)
        self.assertAlmostEqual(vv,.175)
        self.assertAlmostEqual(coordinates(xx,vv,om)[0],p)

    def test_symmetric_modes_independent_closed_form_and_delay(self):
        om=5.
        x,v,p=.03,.35,0.
        t=log(2)/om
        nx,nv=exact(x,v,p,t,om)
        xi,eta=coordinates(x,v,om)
        xp,ep=coordinates(nx,nv,om)
        self.assertAlmostEqual(xp,p+(xi-p)*exp(om*t))
        self.assertAlmostEqual(ep,p+(eta-p)*exp(-om*t))
        self.assertAlmostEqual(xp,.20)
        self.assertLessEqual(xi,.15)
        self.assertGreater(xp,.15)

    def test_in_support_target_fails_friction(self):
        x,v,h,g=.03,.35,.4,10.
        p,_=coordinates(x,v,rate(g,h))
        self.assertTrue(-.15<=p<=.15)
        self.assertAlmostEqual(margin(x,p,h,.12),-.055)
        self.assertAlmostEqual(abs((g/h)*(x-p)),1.75)
        self.assertGreater(abs((g/h)*(x-p)),.12*g)

    def test_variable_height_drift_and_constant_wrong_height(self):
        x,v,p=.03,.35,.10
        om=rate(10.,.4)
        act=gain_with_height(10.,.4,3.)*(x-p)
        self.assertAlmostEqual(act,-2.275)
        self.assertAlmostEqual(v+act/om,-.105)
        new_omega=rate(10.,1.6)
        self.assertAlmostEqual(coordinates(x,v,new_omega)[0],.17)

    def test_zero_normal_not_loaded_support_and_bad_height_rejected(self):
        self.assertEqual(gain_with_height(10.,.4,-10.),0.)
        with self.assertRaises(ValueError):
            rate(10.,0.)
        with self.assertRaises(ValueError):
            rate(float("inf"),.4)


if __name__=="__main__":
    if sys.argv[1:]==["--demo"]:
        om=5.
        x,v=.03,.35
        p=coordinates(x,v,om)[0]
        t=log(2)/om
        print("capture target",p,"captured at t",t,exact(x,v,p,t,om))
        print("after waiting",coordinates(*exact(x,v,0.,t,om),om)[0],
              "friction margin",margin(x,p,.4,.12))
    else:
        unittest.main()
