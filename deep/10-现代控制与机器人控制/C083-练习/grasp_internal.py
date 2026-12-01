"""Synthetic planar grasp map, admissible squeeze interval and internal work."""
from math import isfinite
import sys
import unittest

HALF=.3


def wrench(contact):
    lx,ly,rx,ry=contact
    return lx+rx,ly+ry,HALF*(ry-ly)


def vector(target,common):
    fx,fy,m=target
    ll=(fy-m/HALF)/2
    rr=(fy+m/HALF)/2
    return common+fx/2,ll,fx/2-common,rr


def available(target,mu,capacity):
    data=(*target,*mu,*capacity)
    if not all(isfinite(x) for x in data) or any(x<=0 for x in mu) or min(capacity)<0:
        raise ValueError("positive friction and finite nonnegative capacity required")
    fx,_,_=target
    _,ly,_,ry=vector(target,0.)
    low=max(abs(ly)/mu[0]-fx/2,abs(ry)/mu[1]+fx/2,abs(fx)/2)
    high=min(capacity[0]-fx/2,capacity[1]+fx/2)
    if low>high+1e-12:
        raise ValueError("no feasible common squeeze")
    return low,high


def relative_ports(twist):
    vx,vy,omega=twist
    return vx,vy-HALF*omega,vx,vy+HALF*omega


class Evidence(unittest.TestCase):
    def pair(self,a,b):
        for x,y in zip(a,b):
            self.assertAlmostEqual(x,y,places=10)

    def test_independent_object_wrench_and_couple(self):
        f=(14.,4.,-12.,6.)
        self.pair(wrench(f),(2.,10.,.6))
        self.assertAlmostEqual(-.3*4+.3*6,.6)
        self.pair(vector((2.,10.,.6),13.),f)

    def test_internal_direction_increases_opposition_not_wrench(self):
        base=vector((2.,10.,.6),13.)
        more=vector((2.,10.,.6),20.)
        delta=tuple(y-x for x,y in zip(base,more))
        self.pair(delta,(7.,0.,-7.,0.))
        self.pair(wrench(delta),(0.,0.,0.))
        self.assertGreater(sum(x*x for x in more),sum(x*x for x in base))

    def test_friction_controls_minimum_squeeze_and_caps_can_reject(self):
        target=(2.,10.,.6)
        self.pair(available(target,(.5,.5),(16.,16.)),(13.,15.))
        for c in (13.,13.5,15.):
            lx,ly,rx,ry=vector(target,c)
            self.assertLessEqual(abs(ly),.5*lx+1e-10)
            self.assertLessEqual(abs(ry),-.5*rx+1e-10)
        _,_,rx,ry=vector(target,12.)
        self.assertGreater(abs(ry),-.5*rx)
        with self.assertRaises(ValueError):
            available(target,(.5,.5),(20.,10.))

    def test_static_same_wrench_is_not_actuator_feasibility(self):
        target=(2.,10.,.6)
        f=vector(target,20.)
        self.pair(wrench(f),target)
        self.assertGreater(f[0],16.)
        self.assertGreater(-f[2],16.)
        with self.assertRaises(ValueError):
            available(target,(0.,.5),(16.,16.))

    def test_grasp_dual_velocity_and_internal_zero_object_power(self):
        twist=(.4,-.2,.5)
        ports=relative_ports(twist)
        f=vector((2.,10.,.6),13.)
        object_power=sum(x*y for x,y in zip(wrench(f),twist))
        hand_power=sum(x*y for x,y in zip(f,ports))
        self.assertAlmostEqual(object_power,-.9)
        self.assertAlmostEqual(object_power,hand_power)
        self.assertAlmostEqual(sum(x*y for x,y in zip((7.,0.,-7.,0.),ports)),0.)


if __name__=="__main__":
    if sys.argv[1:]==["--demo"]:
        target=(2.,10.,.6)
        print("common squeeze feasible",available(target,(.5,.5),(16.,16.)))
        for c in (12.,13.,15.,20.):
            f=vector(target,c)
            print(c,f,wrench(f),"squared force",sum(x*x for x in f))
    else:
        unittest.main()
