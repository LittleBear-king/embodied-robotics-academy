"""Pure offline mathematical reference, IEEE binary64 fixtures."""
from fractions import Fraction as F
from itertools import product
from math import cos,sin,sqrt,radians,isfinite
import unittest

ROOT2=sqrt(2)
ROOT3=sqrt(3)
ROOT6=sqrt(6)


def reduced(deg):
    if type(deg) not in (int,F):
        raise ValueError("angle source needs exact integer or rational degrees")
    return (deg+180)%360-180


def input_vector(values,limit):
    if len(values)!=3 or any(type(v) not in (float,int,F) or abs(v)>limit for v in values):
        raise ValueError("three bounded finite values")
    data=tuple(map(float,values))
    if not all(map(isfinite,data)):
        raise ValueError("nonfinite vector")
    return data


def transform(values,deg):
    a,b,c=input_vector(values,10**6)
    alpha=(2*a-b-c)/ROOT6
    beta=(b-c)/ROOT2
    z=(a+b+c)/ROOT3
    t=radians(float(reduced(deg)))
    co,si=cos(t),sin(t)
    return alpha*co+beta*si,-alpha*si+beta*co,z


def inverse(values,deg):
    d,q,z=input_vector(values,3*10**6)
    t=radians(float(reduced(deg)))
    co,si=cos(t),sin(t)
    a,b=d*co-q*si,d*si+q*co
    return 2*a/ROOT6+z/ROOT3,-a/ROOT6+b/ROOT2+z/ROOT3,-a/ROOT6-b/ROOT2+z/ROOT3


class Lab(unittest.TestCase):
    def close(self,a,b):
        for x,y in zip(a,b):
            self.assertLessEqual(abs(x-y),1e-11)

    def test_gold_and_invalid(self):
        self.close(transform((2,-1,-1),0),(ROOT6,0,0))
        self.close(transform((2,-1,-1),90),(0,-ROOT6,0))
        self.close(transform((2,-1,-1),-90),(0,ROOT6,0))
        self.close(transform((1,1,1),90),(0,0,ROOT3))
        big=360*10**18
        self.assertEqual(reduced(big+90),90)
        self.assertEqual(float(big+90),float(big))
        self.close(transform((2,-1,-1),big+90),(0,-ROOT6,0))
        self.assertEqual(reduced(180),-180)
        self.assertEqual(reduced(F(180)-F(1,1000)),F(180)-F(1,1000))
        self.assertEqual(reduced(F(180)+F(1,1000)),F(-180)+F(1,1000))
        for bad in (True,1.5,float("inf"),None):
            with self.assertRaises(ValueError):
                transform((1,2,3),bad)
        for bad in ((1,2),(1,2,True),(0,0,float("nan")),(0,0,10**7)):
            with self.assertRaises(ValueError):
                transform(bad,0)

    def test_independent_exact_quarters(self):
        n=0
        for x in product(range(-3,4),repeat=3):
            # Center the rational triple first, unlike transform.
            z=sum(x)*F(1,3)
            alpha=float(x[0]-z)*sqrt(1.5)
            beta=float(F(x[1]-x[2],2))*ROOT2
            ref=[(alpha,beta),(beta,-alpha),(-alpha,-beta),(-beta,alpha)]
            for quarter in range(-8,9):
                expected=(*ref[quarter%4],float(z)*ROOT3)
                got=transform(x,90*quarter)
                self.close(got,expected)
                self.close(inverse(got,90*quarter),x)
                n+=1
        self.assertEqual(n,5831)

    def test_seam_continuity_and_period(self):
        e=F(1,1000)
        left=transform((2,-1,-1),180-e)
        seam=transform((2,-1,-1),180)
        right=transform((2,-1,-1),180+e)
        self.assertLess(left[1],0)
        self.assertGreater(right[1],0)
        self.assertAlmostEqual(seam[1],0,places=11)
        self.assertLess(abs(right[1]-left[1]),0.0001)
        for x,t in product(((2,3,-1),(0,0,0),(1,1,1),(-2,0,1)),
                           (F(180)-F(1,1000),F(180),F(180)+F(1,1000),F(-1,4),59)):
            out=transform(x,t)
            self.close(out,transform(x,t-360*123456789))
            self.close(inverse(out,t),x)
            self.assertLessEqual(abs(sum(v*v for v in out)-sum(v*v for v in x)),1e-11)


if __name__ == "__main__":
    unittest.main()
