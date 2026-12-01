"""Synthetic strict-feedback quadratic witness and independent integration."""
from fractions import Fraction as F
import math
import sys
import unittest

K=F(1,4)


def alpha(x):
    return -x*x-K*x


def terms(x,v,variant="full"):
    z=v-alpha(x)
    xdot=x*x+v
    d_alpha=(-2*x-K)*xdot
    u=d_alpha-x-K*z
    if variant=="omit-cross":
        u+=x
    elif variant=="omit-chain":
        u-=d_alpha
    elif variant=="clip":
        u=min(1,max(-1,u))
    return xdot,u,z,u-d_alpha


def derivative(x,v,variant):
    xd,_,z,zd=terms(x,v,variant)
    return x*xd+z*zd


def evolve(x,v,end,n):
    dt=end/n
    def rhs(s):
        xd,u,*_=terms(*s)
        return xd,u
    def add(s,k,a):
        return tuple(y+a*dy for y,dy in zip(s,k,strict=True))
    s=(x,v)
    for _ in range(n):
        k1=rhs(s); k2=rhs(add(s,k1,dt/2))
        k3=rhs(add(s,k2,dt/2)); k4=rhs(add(s,k3,dt))
        s=tuple(y+dt*(a+2*b+2*c+d)/6
                for y,a,b,c,d in zip(s,k1,k2,k3,k4,strict=True))
    return s[0],s[1]-alpha(s[0])


class Evidence(unittest.TestCase):
    def test_exact_composite_derivative(self):
        for x,z in ((F(1),F(1)),(F(-3,5),F(1,7)),(F(0),F(-2))):
            v=z+alpha(x)
            xd,_,_,zd=terms(x,v)
            self.assertEqual(xd,-K*x+z)
            self.assertEqual(zd,-x-K*z)
            self.assertEqual(derivative(x,v,"full"),-K*(x*x+z*z))

    def test_missing_cross_explicit_positive_derivative(self):
        x,z=F(1),F(1)
        v=z+alpha(x)
        self.assertEqual(derivative(x,v,"full"),F(-1,2))
        self.assertEqual(derivative(x,v,"omit-cross"),F(1,2))
        # The omitted system is triangular (both eigenvalues -K), so this
        # invalidates this certificate, not a proof of actual instability.
        self.assertEqual(terms(x,v,"omit-cross")[3],-K*z)

    def test_chain_and_clip_fail_independently(self):
        x,z=F(1),F(1)
        v=z+alpha(x)
        self.assertEqual(terms(x,v)[1],F(-47,16))
        self.assertEqual(derivative(x,v,"omit-chain"),F(19,16))
        self.assertEqual(derivative(x,v,"clip"),F(23,16))

    def test_rk4_vs_exact_damped_rotation(self):
        x,z,t=.5,-.3,2
        got=evolve(x,z+alpha(x),t,1000)
        c,s=math.cos(t),math.sin(t)
        expect=(math.exp(-t/4)*(c*x+s*z),math.exp(-t/4)*(-s*x+c*z))
        for a,b in zip(got,expect,strict=True):
            self.assertAlmostEqual(a,b,places=10)
        self.assertAlmostEqual(sum(y*y for y in got),(.5**2+.3**2)*math.exp(-t/2))

    def test_nonzero_original_v_at_zero_error(self):
        x=F(2)
        self.assertNotEqual(alpha(x),0)
        xd,_,z,_=terms(x,alpha(x))
        self.assertEqual(z,0)
        self.assertEqual(xd,-K*x)


if __name__=="__main__":
    if sys.argv[1:]==["--demo"]:
        x=z=F(1)
        for variant in ("full","omit-cross","omit-chain","clip"):
            print(variant,"u",terms(x,z+alpha(x),variant)[1],
                  "Vdot",derivative(x,z+alpha(x),variant))
    else:
        unittest.main()
