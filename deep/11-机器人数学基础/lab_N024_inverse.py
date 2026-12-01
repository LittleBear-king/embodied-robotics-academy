"""Exact two-coordinate modal control witness; synthetic only, no hardware."""
from fractions import Fraction as F
from math import hypot
import unittest

# Columns of U and V are orthonormal in the authored dimensionless coordinates.
U = ((F(3,5),F(-4,5)),(F(4,5),F(3,5)))
V = ((F(5,13),F(-12,13)),(F(12,13),F(5,13)))
SIG = (F(2),F(1,100))
TARGET = (F(1,2),F(1,20))   # modal output coordinates, b = U @ TARGET


def t(a):
    return tuple(zip(*a))


def mv(a,x):
    return tuple(sum(c*v for c,v in zip(row,x)) for row in a)


def mult(a,b):
    return tuple(tuple(sum(x*y for x,y in zip(row,col)) for col in t(b)) for row in a)


def sq(x):
    return sum(y*y for y in x)


def sub(x,y):
    return tuple(a-b for a,b in zip(x,y))


def gain(s, mode, p=F(0)):
    if s<0 or p<0:
        raise ValueError("nonnegative scale and parameter required")
    if mode=="pinv":
        return 1/s if s else F(0)
    if mode=="truncated":
        return 1/s if s>p else F(0)
    if mode=="damped":
        if p <= 0:
            raise ValueError("strictly positive damping required")
        return s/(s*s+p*p)
    raise ValueError("unknown method")


def model(sig):
    return mult(mult(U,((sig[0],0),(0,sig[1]))),t(V))


def run(mode,p=F(0),sig=SIG,y=TARGET):
    a = model(sig)
    b = mv(U,y)
    z = tuple(gain(s,mode,p)*bi for s,bi in zip(sig,y))
    x = mv(V,z)
    r = sub(b,mv(a,x))
    return z,x,mv(t(U),r)


class Tests(unittest.TestCase):
    def test_orthogonal_axes_and_exact_full_solution(self):
        for a in (U,V):
            self.assertEqual(mult(t(a),a),((1,0),(0,1)))
        z,x,r=run("pinv")
        self.assertEqual(z,(F(1,4),5))
        self.assertEqual(r,(0,0))
        self.assertGreater(sq(x),25)

    def test_truncation_only_drops_weak_output(self):
        z,x,r=run("truncated",F(1,20))
        self.assertEqual(z,(F(1,4),0))
        self.assertEqual(r,(0,F(1,20)))
        self.assertEqual(sq(x),F(1,16))
        self.assertEqual(gain(SIG[1],"truncated",SIG[1]),0)

    def test_damped_weak_residual_and_stationarity(self):
        lam=F(1,20)
        z,x,r=run("damped",lam)
        self.assertEqual(z,(F(400,1601),F(5,26)))
        self.assertEqual(r,(F(1,3202),F(5,104)))
        a=model(SIG)
        gradient=mv(t(a),mv(U,r))
        self.assertEqual(gradient,tuple(lam*lam*v for v in x))

    def test_exact_rank_deficiency_minimum_norm(self):
        sig=(F(2),F(0))
        z,x,r=run("pinv",sig=sig)
        self.assertEqual(r,(0,F(1,20)))
        for q in (F(-2),F(3,17),F(2)):
            alt=mv(V,(z[0],q))
            self.assertEqual(mv(model(sig),alt),mv(model(sig),x))
            self.assertGreater(sq(alt),sq(x))

    def test_gain_limit_and_threshold_discontinuity(self):
        l=F(1,20)
        for s in (F(0),F(1,10**6),l,F(1),F(100)):
            self.assertLessEqual(gain(s,"damped",l),1/(2*l))
        self.assertEqual(gain(l,"damped",l),1/(2*l))
        self.assertEqual(gain(l,"truncated",l),0)
        self.assertGreater(gain(l+F(1,10**8),"truncated",l),19)

    def test_output_noise_along_each_axis_is_transferred_differently(self):
        delta=F(1,10**4)
        for mode,p in (("pinv",F(0)),("truncated",F(1,20)),("damped",F(1,20))):
            z,*_=run(mode,p)
            for axis in (0,1):
                b=list(TARGET); b[axis]+=delta
                actual=sub(run(mode,p,y=b)[0],z)
                self.assertEqual(actual[axis],delta*gain(SIG[axis],mode,p))
                self.assertEqual(actual[1-axis],0)

    def test_invalid_damping_rejected(self):
        for p in (F(0),F(-1)):
            with self.assertRaises(ValueError):
                run("damped",p)


if __name__=="__main__":
    for mode,p in (("pinv",F(0)),("truncated",F(1,20)),("damped",F(1,20))):
        z,x,r=run(mode,p)
        print(mode, "z=",tuple(map(str,z)), "modal residual=",tuple(map(str,r)),
              f"input norm={hypot(*x):.9g}",f"residual norm={hypot(*r):.9g}")
    unittest.main()
