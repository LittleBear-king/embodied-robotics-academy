"""Planar inertial teaching fixture, no device access."""
from dataclasses import dataclass
from math import cos, sin, isfinite, pi, hypot
import argparse
import unittest

G=9.81


def rot(a, u):
    c,s=cos(a),sin(a)
    x,z=u
    return c*x-s*z,s*x+c*z


@dataclass(frozen=True)
class State:
    theta: float
    v: tuple
    p: tuple


ZERO=State(0.,(0.,0.),(0.,0.))


def specific(theta, acceleration):
    return rot(-theta,(acceleration[0],acceleration[1]+G))


def propagate(state, omega, f, dt, method="mid"):
    if dt<=0 or not all(isfinite(a) for a in (dt,omega,*f)):
        raise ValueError("invalid or nonpositive step input")
    if method not in {"mid","left"}:
        raise ValueError("unsupported integration scheme")
    # The lab constructs inputs for each stated interval; it does not parse IMU timestamps.
    direction=state.theta+(omega*dt/2 if method=="mid" else 0)
    fx,fz=rot(direction,f)
    a=(fx,fz-G)
    v=tuple(old+dt*aa for old,aa in zip(state.v,a))
    p=tuple(old+dt*vv+(dt*dt/2*aa if method=="mid" else 0)
            for old,vv,aa in zip(state.p,state.v,a))
    return State(state.theta+omega*dt,v,p)


def fixed_trace(s, accel, steps, method="mid"):
    f=specific(s.theta,accel)
    for d in steps:
        s=propagate(s,0.,f,d,method)
    return s


def rotating_exact(t,w=.8,f=3.):
    return State(w*t,(f*sin(w*t)/w, f*(1-cos(w*t))/w-G*t),
                 (f*(1-cos(w*t))/w**2,f*(t/w-sin(w*t)/w**2)-G*t*t/2))


def rotating_trace(n, method):
    s=ZERO
    for _ in range(n):
        s=propagate(s,.8,(3.,0.),1.8/n,method)
    return s


def errors(s, t):
    return hypot(*(a-b for a,b in zip(s.v,t.v))),hypot(*(a-b for a,b in zip(s.p,t.p)))


class Check(unittest.TestCase):
    def assert_pairs(self,x,y):
        for a,b in zip(x,y):
            self.assertAlmostEqual(a,b,places=12)

    def test_static_tilt_and_gravity_sign(self):
        theta=pi/3
        f=specific(theta,(0,0))
        self.assert_pairs(f,(G*sin(theta),G*cos(theta)))
        a=propagate(State(theta,(0.,0.),(0.,0.)),0.,f,.7)
        self.assert_pairs(a.v,(0,0)); self.assert_pairs(a.p,(0,0))
        free=propagate(ZERO,0.,(0.,0.),2.)
        self.assert_pairs(free.v,(0,-2*G))
        self.assert_pairs(free.p,(0,-2*G))

    def test_known_attitude_world_x_direction(self):
        self.assert_pairs(rot(pi/2,(1,0)),(0,1))
        self.assert_pairs(rot(-pi/2,(0,1)),(1,0))

    def test_constant_speed_and_acceleration_nonuniform(self):
        h=[.07,.2,.31,.42]
        s=State(.31,(2,-.4),(8.,-.2))
        y=fixed_trace(s,(0.,0.),h)
        self.assert_pairs(y.v,(2,-.4)); self.assert_pairs(y.p,(10.,-.6))
        x=fixed_trace(s,(1.2,.6),h)
        self.assert_pairs(x.v,(3.2,.2)); self.assert_pairs(x.p,(10.6,-.3))

    def test_left_position_bias_exact_at_constant_accel(self):
        h=.025
        y=fixed_trace(ZERO,(2.,0.),[h]*40,"left")
        self.assert_pairs(y.v,(2.,0.))
        self.assert_pairs(y.p,(.975,0.))

    def test_rotating_exact_and_refinement(self):
        g=rotating_exact(1.8)
        for scheme,lo,hi in (("left",1.8,2.2),("mid",3.8,4.2)):
            a=errors(rotating_trace(20,scheme),g)
            b=errors(rotating_trace(40,scheme),g)
            for x,y in zip(a,b):
                self.assertTrue(lo < x/y < hi, (scheme,x/y))
            self.assertTrue(errors(rotating_trace(80,scheme),g)[1]<b[1])

    def test_missing_or_nonpositive_time_not_integrated(self):
        for d in (0.,-.1,float("nan")):
            with self.assertRaises(ValueError):
                propagate(ZERO,0.,(0.,0.),d)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--test",action="store_true")
    a=p.parse_args()
    if a.test:
        unittest.main(argv=["inertial_planar.py"],verbosity=2)
    else:
        g=rotating_exact(1.8)
        print("analytical",g)
        for method in ("left","mid"):
            for n in (20,40,80):
                print(method,n,"velocity and position errors",errors(rotating_trace(n,method),g))
