"""Fixed/variable-height biped templates, no simulation or hardware dependency."""
from math import pi, cos, sin, sqrt, cosh, sinh, isfinite
import sys
import unittest

DUR=.4
G=10.
M=5.
P=.1
INITIAL=(.04,.25)


def flat(t):
    return .5,0.,0.


def profile(t,amp=.1):
    w=pi/DUR
    return (.5+amp*(1-cos(w*t))/2, amp*w*sin(w*t)/2, amp*w*w*cos(w*t)/2)


def effective(z,az):
    if not all(isfinite(x) for x in (z,az)) or z<=0 or G+az<=0:
        raise ValueError("positive height and loaded support required")
    return (G+az)/z


def rhs(t,state,height):
    x,v=state
    z,_,az=height(t)
    return v,effective(z,az)*(x-P)


def integrate(height,n):
    h=DUR/n
    s=INITIAL
    for i in range(n):
        t=i*h
        ka=rhs(t,s,height)
        kb=rhs(t+h/2,tuple(x+h*d/2 for x,d in zip(s,ka)),height)
        kc=rhs(t+h/2,tuple(x+h*d/2 for x,d in zip(s,kb)),height)
        kd=rhs(t+h,tuple(x+h*d for x,d in zip(s,kc)),height)
        s=tuple(x+h*(a+2*b+2*c+d)/6 for x,a,b,c,d in zip(s,ka,kb,kc,kd))
    return s


def exact_flat(t):
    x,v=INITIAL
    w=sqrt(G/.5)
    return (P+(x-P)*cosh(w*t)+v*sinh(w*t)/w,
            w*(x-P)*sinh(w*t)+v*cosh(w*t))


def required_pressure(x,ax,z,az,angular_rate=0.):
    effective(z,az)
    return x+(angular_rate-M*z*ax)/(M*(G+az))


class Evidence(unittest.TestCase):
    def test_flat_numeric_path_matches_independent_closed_form(self):
        for x,r in zip(integrate(flat,100),exact_flat(DUR)):
            self.assertAlmostEqual(x,r,places=8)

    def test_same_initial_height_different_acceleration_and_endpoint(self):
        fixed=rhs(0.,INITIAL,flat)[1]
        revised=rhs(0.,INITIAL,profile)[1]
        self.assertEqual(profile(0.)[0],flat(0.)[0])
        self.assertAlmostEqual(fixed,-1.2)
        self.assertAlmostEqual(revised-fixed,-.006*pi*pi/(DUR*DUR))
        coarse=integrate(profile,50)
        fine=integrate(profile,100)
        for x,y in zip(coarse,fine):
            self.assertAlmostEqual(x,y,places=7)
        self.assertGreater(abs(fine[0]-exact_flat(DUR)[0]),.01)

    def test_vertical_load_cap_not_verified_by_fixed_height(self):
        nflat=M*(G+flat(0.)[2])
        n0=M*(G+profile(0.)[2])
        n1=M*(G+profile(DUR)[2])
        self.assertEqual(nflat,50.)
        self.assertGreater(n0,60.)
        self.assertLess(n1,35.)
        self.assertAlmostEqual((n0+n1)/2,nflat)

    def test_pressure_inversion_requires_vertical_and_angular_rate(self):
        x,ax=.04,.3
        z,_,az=profile(0.)
        f=required_pressure(x,ax,z,az,1.)
        n=M*(G+az)
        self.assertAlmostEqual(n*(f-x)+z*M*ax,1.)
        self.assertAlmostEqual(required_pressure(x,ax,.5,0.),.025)
        self.assertGreater(required_pressure(x,ax,z,az),.025)

    def test_unloaded_invalid_contact_and_bad_height(self):
        for z,az in ((.5,-10.),(.5,-11.),(0.,3.),(float("nan"),0.)):
            with self.assertRaises(ValueError):
                effective(z,az)
        self.assertLess(profile(DUR,amp=.4)[2],-10.)


if __name__=="__main__":
    if sys.argv[1:]==["--demo"]:
        f=exact_flat(DUR)
        v=integrate(profile,100)
        print("same x,v initially",INITIAL,"fixed terminal",f,"variable terminal",v,
              "horizontal terminal difference",tuple(a-b for a,b in zip(v,f)))
        print("fixed vertical load",M*G,"variable endpoints",
              tuple(M*(G+profile(t)[2]) for t in (0.,DUR)))
    else:
        unittest.main()
