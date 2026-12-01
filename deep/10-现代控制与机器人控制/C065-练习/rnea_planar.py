"""Planar fixed-base Newton–Euler recursion with independent Lagrange check."""
import unittest
import sys
from math import sin, cos, pi

L1, L2, C1, C2 = .3, .2, .15, .1
M1, M2, I1, I2, GRAV = 1.2, .7, .009, .004, 9.81


def add(a,b):
    return a[0]+b[0],a[1]+b[1]


def scale(s,a):
    return s*a[0],s*a[1]


def cross(a,b):
    return a[0]*b[1]-a[1]*b[0]


def rot90(a):
    return -a[1],a[0]


def point(a,r):
    return r*cos(a),r*sin(a)


def rel_acc(r,w,alpha):
    return add(scale(alpha,rot90(r)),scale(-w*w,r))


def rnea(q,v,acc,external=(0.,0.),couple=0.,gravity=GRAV):
    a,b=q
    w1,wrel=v
    aa1,aarel=acc
    w2,aa2=w1+wrel,aa1+aarel
    r1,s1=point(a,L1),point(a,C1)
    s2,tip=point(a+b,C2),point(a+b,L2)
    j2acc=rel_acc(r1,w1,aa1)
    ac1=rel_acc(s1,w1,aa1)
    ac2=add(j2acc,rel_acc(s2,w2,aa2))
    d1,d2=(scale(m,add(ac,(0.,gravity))) for m,ac in ((M1,ac1),(M2,ac2)))
    f2=add(d2,scale(-1.,external))
    t2=I2*aa2+cross(s2,d2)-cross(tip,external)-couple
    f1=add(d1,f2)
    t1=I1*aa1+cross(s1,d1)+t2+cross(r1,f2)
    return (t1,t2),(j2acc,ac1,ac2,d1,d2,f1,f2)


def lagrange(q,v,acc,external=(0.,0.),couple=0.,gravity=GRAV):
    a,b=q
    u,w=v
    aa,ab=acc
    d=I2+M2*C2*C2
    big=I1+M1*C1*C1+M2*L1*L1+d
    beta=M2*L1*C2
    p=beta*cos(b)
    h=-beta*sin(b)
    g2=M2*gravity*C2*cos(a+b)
    x,y=external
    t_ext2=L2*(-sin(a+b)*x+cos(a+b)*y)+couple
    return ((big+2*p)*aa+(d+p)*ab+h*(2*u*w+w*w)
            +(M1*C1+M2*L1)*gravity*cos(a)+g2
            -L1*(-sin(a)*x+cos(a)*y)-t_ext2,
            (d+p)*aa+d*ab-h*u*u+g2-t_ext2)


class Evidence(unittest.TestCase):
    def check_pair(self,actual,expected):
        for a,b in zip(actual,expected):
            self.assertAlmostEqual(a,b,places=10)

    def test_hand_witness_one_nonzero_speed(self):
        args=((0.,pi/2),(2.,-1.),(.1,.4),(6.,-2.))
        tau,tr=rnea(*args)
        self.check_pair(tau,(5.7043,1.2895))
        self.check_pair(tr[0],(-1.2,.03))
        self.check_pair(tr[2],(-1.25,-.07))
        self.check_pair(lagrange(*args),tau)

    def test_hand_witness_two_static_speed_nonzero_acceleration(self):
        args=((pi/2,-pi/2),(0.,0.),(.3,-.2),(2.,5.))
        tau,tr=rnea(*args)
        self.check_pair(tau,(.3175,-.3122))
        self.check_pair(tr[0],(-.09,0.))
        self.check_pair(tr[2],(-.09,.01))
        self.check_pair(lagrange(*args),tau)

    def test_independent_formula_and_pure_couple(self):
        for b in (0.,.5,pi):
            args=((.7,b),(-.4,1.2),(.8,-.9),(1.,-2.))
            self.check_pair(rnea(*args,couple=.31)[0],lagrange(*args,couple=.31))
            zero=rnea(*args)[0]
            for c,n in zip(rnea(*args,couple=.31)[0],zero):
                self.assertAlmostEqual(c-n,-.31)

    def test_reverse_force_subtree_and_whole_balance(self):
        q=(.5,-.9)
        ext=(2.,1.)
        _,tr=rnea(q,(0.,0.),(0.,0.),ext)
        d1,d2,f1,f2=tr[3:]
        self.check_pair(add(f2,ext),d2)
        self.check_pair(add(f1,ext),add(d1,d2))
        self.check_pair(f1,(-2.,(M1+M2)*GRAV-1.))

    def test_bad_external_sign_measurably_different(self):
        q=(0.,pi/2)
        args=(q,(0.,0.),(0.,0.))
        p=rnea(*args,external=(6.,-2.),gravity=0.)[0]
        n=rnea(*args,external=(-6.,2.),gravity=0.)[0]
        self.check_pair(p,(1.8,1.2))
        self.check_pair(n,(-1.8,-1.2))


if __name__ == "__main__":
    if sys.argv[1:] == ["--demo"]:
        for args in (((0.,pi/2),(2.,-1.),(.1,.4),(6.,-2.)),
                     ((pi/2,-pi/2),(0.,0.),(.3,-.2),(2.,5.))):
            tau, trace=rnea(*args)
            print("tau",tau,"a_elbow",trace[0],"a_com2",trace[2],
                  "closed-form",lagrange(*args))
    else:
        unittest.main()
