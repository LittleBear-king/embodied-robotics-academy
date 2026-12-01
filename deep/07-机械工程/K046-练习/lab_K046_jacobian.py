"""Paper two-link Jacobian and signed virtual power; no actuators."""
from math import cos,sin,pi,isclose
import unittest


def point(q):
    a,b=q
    return 2*cos(a)+cos(a+b),2*sin(a)+sin(a+b)


def jac(q):
    a,b=q
    return ((-2*sin(a)-sin(a+b),-sin(a+b)),
            (2*cos(a)+cos(a+b),cos(a+b)))


def dot(a,b):
    return sum(x*y for x,y in zip(a,b))


def velocity(q,dq):
    return tuple(dot(row,dq) for row in jac(q))


def torque(q,force):
    return tuple(dot(col,force) for col in zip(*jac(q)))


def det(j):
    return j[0][0]*j[1][1]-j[0][1]*j[1][0]


class Tests(unittest.TestCase):
    def match(self,p,q):
        for a,b in zip(p,q):
            self.assertAlmostEqual(a,b)

    def test_hand_cases(self):
        self.match(torque((0,0),(4,-2)),(-6,-2))
        self.match(torque((0,pi/2),(4,-2)),(-8,-4))

    def test_signed_power(self):
        for q in ((0,0),(0,pi/2),(.4,-.7)):
            f,dq=(4,-2),(1,-2)
            self.assertAlmostEqual(dot(f,velocity(q,dq)),dot(torque(q,f),dq))
        self.assertAlmostEqual(dot((4,-2),velocity((0,0),(1,-2))),-2)

    def test_independent_difference(self):
        h=1e-6
        q=(.4,-.7)
        for dq in ((1,0),(0,1),(1,-2)):
            p=point(tuple(a+h*b for a,b in zip(q,dq)))
            m=point(tuple(a-h*b for a,b in zip(q,dq)))
            self.match(velocity(q,dq),tuple((a-b)/(2*h) for a,b in zip(p,m)))

    def test_independent_moment_arm(self):
        q=(.3,.8); fx,fy=4,-2
        x,y=point(q)
        u,v=(2*cos(q[0]),2*sin(q[0]))
        self.match(torque(q,(fx,fy)),(x*fy-y*fx,(x-u)*fy-(y-v)*fx))

    def test_singular_not_zero_everything(self):
        self.assertAlmostEqual(det(jac((0,0))),0)
        self.assertAlmostEqual(det(jac((0,pi/2))),2)
        self.match(torque((0,0),(1,0)),(0,0))
        self.match(velocity((0,0),(0,1)),(0,1))


if __name__=="__main__":
    unittest.main(verbosity=2)
