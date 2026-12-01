"""Synthetic planar 2R manipulator: mass and gyroscopic-energy tests."""
import sys
import unittest
from math import sin, cos, pi

L, C1, C2, M1, M2, I1, I2 = .3, .15, .1, 1.2, .7, .009, .004
B = M2 * L * C2
D = I2 + M2 * C2**2
A = I1 + M1*C1**2 + M2*L**2 + D


def mass(q):
    b = B*cos(q[1])
    return ((A+2*b, D+b), (D+b, D))


def coriolis(q, v):
    h = -B*sin(q[1])
    a, b = v
    return ((h*b, h*(a+b)), (-h*a, 0.))


def dot(a,b):
    return sum(x*y for x,y in zip(a,b))


def mv(a,v):
    return tuple(dot(row,v) for row in a)


def kinetic_independent(q,v):
    a,b = q
    u,w = v
    e = ( -sin(a), cos(a))
    f = ( -sin(a+b), cos(a+b))
    v1 = tuple(C1*u*x for x in e)
    v2 = tuple(L*u*x+C2*(u+w)*y for x,y in zip(e,f))
    return (M1*dot(v1,v1)+M2*dot(v2,v2)+I1*u*u+I2*(u+w)**2)/2


def derivative(q,v, step=1e-5):
    p = mass(tuple(x + step*y for x,y in zip(q,v)))
    m = mass(tuple(x - step*y for x,y in zip(q,v)))
    return tuple(tuple((a-b)/(2*step) for a,b in zip(x,y)) for x,y in zip(p,m))


class Evidence(unittest.TestCase):
    def test_mass_symmetry_pd_and_independent_link_energy(self):
        for angle in (0., .37, pi/2, pi):
            q = (.26, angle)
            m = mass(q)
            self.assertEqual(m[0][1],m[1][0])
            self.assertGreater(m[0][0],0)
            self.assertGreater(m[0][0]*m[1][1]-m[1][0]**2,.0006)
            for v in ((1.,0.),(0.,1.),(.6,-.9)):
                self.assertAlmostEqual(dot(v,mv(m,v))/2,kinetic_independent(q,v))

    def test_hand_values_at_right_angle(self):
        m=mass((0.,pi/2))
        for x,y in zip((m[0][0],m[0][1],m[1][1]),(.110,.011,.011)):
            self.assertAlmostEqual(x,y)
        self.assertAlmostEqual(kinetic_independent((0.,pi/2),(2.,-1.)),.2035)

    def test_skew_via_fd_and_nonzero_scalar_cancellation(self):
        q, v = (.51, pi/2), (2.,-1.)
        md, cc = derivative(q,v), coriolis(q,v)
        sk = tuple(tuple(x-2*y for x,y in zip(row,c)) for row,c in zip(md,cc))
        for i in range(2):
            for j in range(2):
                self.assertAlmostEqual(sk[i][j],-sk[j][i],places=9)
        p = dot(v,mv(cc,v))
        self.assertAlmostEqual(p,.042)
        self.assertAlmostEqual(dot(v,mv(md,v))/2,p,places=9)

    def test_independent_power_balance_for_arbitrary_acceleration(self):
        q,v,acc = (.37,pi/2),(2.,-1.),(.1,.4)
        h=1e-5
        kp=kinetic_independent(tuple(x+h*y for x,y in zip(q,v)),
                               tuple(x+h*y for x,y in zip(v,acc)))
        km=kinetic_independent(tuple(x-h*y for x,y in zip(q,v)),
                               tuple(x-h*y for x,y in zip(v,acc)))
        power=(kp-km)/(2*h)
        tau=tuple(a+b for a,b in zip(mv(mass(q),acc),mv(coriolis(q,v),v)))
        self.assertAlmostEqual(power,dot(v,tau),places=8)
        self.assertGreater(abs(power-dot(v,mv(mass(q),acc))),.04)

    def test_configuration_difference_not_translation_invariant_error(self):
        self.assertEqual(mass((-.5,.7)),mass((.9,.7)))
        self.assertAlmostEqual(mass((0.,0.))[0][0]-mass((0.,pi))[0][0],.084)


if __name__ == "__main__":
    if sys.argv[1:] == ["--demo"]:
        q,v=(.51,pi/2),(2.,-1.)
        print("mass",mass(q))
        print("kinetic",kinetic_independent(q,v))
        print("half_Mdot",dot(v,mv(derivative(q,v),v))/2,
              "C_power",dot(v,mv(coriolis(q,v),v)))
    else:
        unittest.main()
