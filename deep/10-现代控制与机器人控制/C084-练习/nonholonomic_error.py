"""Synthetic differential drive, contact constraint, and body tracking error."""
from math import cos, sin, atan2, isfinite
import sys
import unittest

R, L=.08,.36


def wraps(a):
    return atan2(sin(a),cos(a))


def wheels(w_left,w_right):
    return R*(w_right+w_left)/2, R*(w_right-w_left)/L


def inverse(v,omega):
    return (v-L*omega/2)/R,(v+L*omega/2)/R


def derivative(q,v,omega):
    return cos(q[2])*v,sin(q[2])*v,omega


def residual(q,qdot):
    return -sin(q[2])*qdot[0]+cos(q[2])*qdot[1]


def advance(q,v,omega,dt):
    x,y,theta=q
    if not all(isfinite(a) for a in (*q,v,omega,dt)):
        raise ValueError("finite inputs required")
    turn=omega*dt
    # Mid-heading arc identity and continuous limit at zero turning.
    z=turn/2
    area=1. if z==0. else sin(z)/z
    return x+dt*v*area*cos(theta+z),y+dt*v*area*sin(theta+z),theta+turn


def tracking(q,target):
    dx,dy=target[0]-q[0],target[1]-q[1]
    c,s=cos(q[2]),sin(q[2])
    return c*dx+s*dy,-s*dx+c*dy,wraps(target[2]-q[2])


def tracking_derivative(e,v,omega,target_v,target_omega):
    x,y,a=e
    return target_v*cos(a)-v+omega*y,target_v*sin(a)-omega*x,target_omega-omega


class Evidence(unittest.TestCase):
    def pair(self,a,b,places=10):
        for x,y in zip(a,b):
            self.assertAlmostEqual(x,y,places=places)

    def test_independent_wheel_speeds_and_lateral_rejection(self):
        v,o=wheels(2.,5.)
        self.pair((v,o),(.28,2/3))
        self.pair(inverse(v,o),(2.,5.))
        q=(1.,2.,.7)
        self.assertAlmostEqual(residual(q,derivative(q,v,o)),0.)
        self.assertAlmostEqual(residual(q,(-sin(.7),cos(.7),0.)),1.)

    def test_arc_matches_independent_world_circle(self):
        q=(0.,0.,0.)
        self.pair(advance(q,.28,2/3,1.2),(.42*sin(.8),.42*(1-cos(.8)),.8))
        self.pair(advance(q,.28,0.,1.2),(.336,0.,0.))

    def test_finite_difference_checks_rotating_tracking_error(self):
        q,target=(.2,-.1,.6),(1.,.3,1.1)
        u,ut=(.4,.9),(.25,-.3)
        h=1e-6
        ep=tracking(advance(q,*u,h),advance(target,*ut,h))
        em=tracking(advance(q,*u,-h),advance(target,*ut,-h))
        self.pair(tuple((a-b)/(2*h) for a,b in zip(ep,em)),
                  tracking_derivative(tracking(q,target),*u,*ut),places=8)

    def test_composition_lateral_motion_without_sideways_velocity(self):
        a=.1
        q=(0.,0.,0.)
        for v,o in ((0.,1.),(1.,0.),(0.,-1.),(-1.,0.)):
            self.assertAlmostEqual(residual(q,derivative(q,v,o)),0.)
            q=advance(q,v,o,a)
        self.pair(q,(a*(cos(a)-1),a*sin(a),0.))
        self.assertGreater(q[1],.009)

    def test_individual_velocity_bounds_do_not_imply_wheel_pair_feasible(self):
        v,o=.75,3.
        self.assertLess(v,R*10)
        self.assertLess(o,2*R*10/L)
        wl,wr=inverse(v,o)
        self.assertAlmostEqual(wl,2.625)
        self.assertAlmostEqual(wr,16.125)
        self.assertGreater(wr,10.)


if __name__=="__main__":
    if sys.argv[1:]==["--demo"]:
        v,o=wheels(2.,5.)
        print("v, omega",v,o,"end of arc",advance((0.,0.,0.),v,o,1.2))
        print("nominal v/omega demands require wheel speeds",inverse(.75,3.))
    else:
        unittest.main()
