"""Synthetic Coulomb cut and polyhedral approximations, no device interfaces."""
import sys
from math import sqrt, hypot, isfinite
import unittest


def margins(f,mu):
    x,y,n=f
    if not all(isfinite(v) for v in (x,y,n,mu)) or mu<0:
        raise ValueError("finite samples and nonnegative friction required")
    r=mu*n
    return (n,r-hypot(x,y),r-abs(x)-abs(y),r-max(abs(x),abs(y)))


def feasible(f,mu,shape):
    n,*m=margins(f,mu)
    return n>=0 and m[{"circle":0,"inner":1,"outer":2}[shape]]>=-1e-12


def optimizer(diagonal,mu,n,shape):
    """Exact support witnesses for a unit diagonal or x direction at fixed n."""
    r=mu*n
    if not diagonal:
        return (r,0.,n)
    if shape=="inner":
        return (r,0.,n)
    if shape=="outer":
        return (r,r,n)
    return (r/sqrt(2),r/sqrt(2),n)


def tangent_slip(v,mu,n):
    mag=hypot(*v)
    if mag<=0 or n<0 or mu<0:
        raise ValueError("nonzero slip and nonnegative contact parameters")
    return tuple(-mu*n*x/mag for x in v)


def dot(a,b):
    return sum(x*y for x,y in zip(a,b))


class Evidence(unittest.TestCase):
    def test_optimizer_feasible_outer_not_circular(self):
        for shape,goal in (("outer",10.),("circle",5*sqrt(2)),("inner",5.)):
            f=optimizer(True,.5,10.,shape)
            self.assertAlmostEqual(f[0]+f[1],goal)
            self.assertTrue(feasible(f,.5,shape))
        wrong=optimizer(True,.5,10.,"outer")
        self.assertFalse(feasible(wrong,.5,"circle"))
        self.assertAlmostEqual(margins(wrong,.5)[1],5-5*sqrt(2))

    def test_inner_rejects_valid_diagonal_but_axis_agrees(self):
        ff=(3.4,3.4,10.)
        self.assertTrue(feasible(ff,.5,"circle"))
        self.assertFalse(feasible(ff,.5,"inner"))
        for shape in ("inner","outer","circle"):
            self.assertTrue(feasible(optimizer(False,.5,10.,shape),.5,shape))
            self.assertAlmostEqual(optimizer(False,.5,10.,shape)[0],5.)

    def test_nested_constraints_and_rotation_witness(self):
        for i in range(-8,9):
            for j in range(-8,9):
                f=(float(i),float(j),10.)
                self.assertTrue(not feasible(f,.5,"inner") or feasible(f,.5,"circle"))
                self.assertTrue(not feasible(f,.5,"circle") or feasible(f,.5,"outer"))
        a=(4.9,0.,10.)
        b=(4.9/sqrt(2),4.9/sqrt(2),10.)
        self.assertAlmostEqual(margins(a,.5)[1],margins(b,.5)[1])
        self.assertTrue(feasible(a,.5,"inner"))
        self.assertFalse(feasible(b,.5,"inner"))

    def test_sliding_direction_and_dissipation_independent_of_feasibility(self):
        v=(3.,4.)
        ft=tangent_slip(v,.5,10.)
        self.assertEqual(ft,(-3.,-4.))
        self.assertAlmostEqual(dot(ft,v),-25.)
        self.assertTrue(feasible((*ft,10.),.5,"circle"))
        self.assertTrue(feasible((3.,4.,10.),.5,"circle"))
        self.assertGreater(dot((3.,4.),v),0.)
        with self.assertRaises(ValueError):
            tangent_slip((0.,0.),.5,10.)

    def test_normal_and_nonfinite_rejected(self):
        for shape in ("circle","inner","outer"):
            self.assertFalse(feasible((0.,0.,-.1),.5,shape))
            self.assertTrue(feasible((0.,0.,0.),.5,shape))
            self.assertFalse(feasible((.1,0.,0.),.5,shape))
        with self.assertRaises(ValueError):
            margins((float("nan"),0.,10.),.5)
        with self.assertRaises(ValueError):
            margins((0.,0.,10.),-.5)


if __name__=="__main__":
    if sys.argv[1:]==["--demo"]:
        for shape in ("inner","circle","outer"):
            f=optimizer(True,.5,10.,shape)
            print(shape,"force",f,"objective",sum(f[:2]),"circular margin",margins(f,.5)[1])
    else:
        unittest.main()
