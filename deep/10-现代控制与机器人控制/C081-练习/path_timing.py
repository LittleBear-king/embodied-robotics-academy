"""Offline 2R arm: same geometry, time scaling and independent checks."""
from math import sin, cos, isfinite
import sys
import unittest

V_LIMIT=(1.5,1.5)
TAU_LIMIT=(4.7,1.0)


def path(s):
    return (.2+.6*s,-.4+.3*s+.1*s*s),(.6,.3+.2*s),(0.,.2)


def timing(u,duration):
    if duration<=0 or not isfinite(duration) or not 0<=u<=1:
        raise ValueError("valid time and positive duration required")
    s=u**3*(10+u*(-15+6*u))
    sd=30*u*u*(1-u)**2/duration
    sdd=60*u*(1-u)*(1-2*u)/(duration*duration)
    return s,sd,sdd


def trajectory(u,duration):
    s,sd,sdd=timing(u,duration)
    q,qs,qss=path(s)
    v=tuple(d*sd for d in qs)
    a=tuple(d*sdd+dd*sd*sd for d,dd in zip(qs,qss))
    return q,v,a


def torque(q,v,a):
    q1,q2=q
    u,w=v
    aa,ab=a
    p=.021*cos(q2)
    h=-.021*sin(q2)
    g2=.07*9.81*cos(q1+q2)
    return ((.110+2*p)*aa+(.011+p)*ab+h*(2*u*w+w*w)+.39*9.81*cos(q1)+g2,
            (.011+p)*aa+.011*ab-h*u*u+g2)


def scan(duration,steps=1000,taulimit=TAU_LIMIT):
    speeds=[0.,0.]
    torques=[0.,0.]
    for i in range(steps+1):
        q,v,a=trajectory(i/steps,duration)
        for target,xx in ((speeds,v),(torques,torque(q,v,a))):
            for j,y in enumerate(xx):
                target[j]=max(target[j],abs(y))
    return (tuple(speeds),tuple(torques),
            tuple(x-y for x,y in zip(speeds,V_LIMIT)),
            tuple(x-y for x,y in zip(torques,taulimit)))


class Evidence(unittest.TestCase):
    def test_same_path_and_inverse_time_scaling(self):
        for u in (0.,.25,.5,.9,1.):
            q,v,a=trajectory(u,1.)
            q2,v2,a2=trajectory(u,2.)
            self.assertEqual(q,q2)
            self.assertEqual(tuple(x/2 for x in v),v2)
            self.assertEqual(tuple(x/4 for x in a),a2)
        mid=trajectory(.5,1.)
        self.assertAlmostEqual(mid[1][0],1.125)
        self.assertAlmostEqual(mid[2][0],0.)
        self.assertAlmostEqual(mid[2][1],.703125)

    def test_independent_central_difference_in_physical_time(self):
        t,dt,dur=.31,1e-4,.8
        q,v,a=trajectory(t/dur,dur)
        p=trajectory((t+dt)/dur,dur)[0]
        m=trajectory((t-dt)/dur,dur)[0]
        for x,y,old,vel,acc in zip(p,m,q,v,a):
            self.assertAlmostEqual((x-y)/(2*dt),vel,places=6)
            self.assertAlmostEqual((x+y-2*old)/(dt*dt),acc,places=5)

    def test_scan_sign_switches_for_same_geometry(self):
        fast=scan(.5)
        slow=scan(2.)
        self.assertGreater(fast[2][0],0.)
        self.assertGreater(fast[3][0],0.)
        self.assertLess(slow[2][0],0.)
        self.assertLess(slow[3][0],0.)

    def test_gravity_at_rest_is_irreducible_by_time_scaling(self):
        expected=.46*9.81*cos(.2)
        self.assertGreater(expected,4.)
        for dur in (.5,1.,2.,10.):
            q,v,a=trajectory(0.,dur)
            self.assertEqual(v,(0.,0.))
            self.assertEqual(a,(0.,0.))
            self.assertAlmostEqual(torque(q,v,a)[0],expected)
            self.assertGreater(scan(dur,taulimit=(4.,1.))[3][0],.4)

    def test_bad_time_and_curvature_is_not_ignorable(self):
        with self.assertRaises(ValueError):
            trajectory(.5,0.)
        q,v,a=trajectory(.5,1.)
        proper=torque(q,v,a)
        omitted=torque(q,v,(0.,0.))
        self.assertGreater(abs(proper[0]-omitted[0]),.01)
        self.assertGreater(abs(proper[1]-omitted[1]),.005)


if __name__=="__main__":
    if sys.argv[1:]==["--demo"]:
        for dur in (.5,1.,2.,5.):
            print("T",dur,"speed,torque,speed residual,torque residual",scan(dur))
    else:
        unittest.main()
