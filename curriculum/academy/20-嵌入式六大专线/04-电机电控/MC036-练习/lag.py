"""Offline synthetic angle and vector arithmetic only."""
from math import cos, sin, radians, hypot
from cmath import rect
from fractions import Fraction as F
from itertools import product
import unittest


def accumulated(source, use, segments):
    if not 0 <= source <= use:
        raise ValueError("time")
    cursor=source
    result=F(0)
    for a,b,w in segments:
        if not a == cursor < b <= use or type(w) not in (int,F):
            raise ValueError("rate window")
        result+=(b-a)*w
        cursor=b
    if cursor!=use:
        raise ValueError("missing rates")
    return result  # degrees, for rates in deg/ms and time in ms


def mixed(d,q,delta):
    t=radians(delta % 360)
    c,s=cos(t),sin(t)
    return d*c-q*s,d*s+q*c


class Lab(unittest.TestCase):
    def near(self,a,b):
        for x,y in zip(a,b):
            self.assertAlmostEqual(x,y,places=11)

    def test_gold(self):
        self.assertEqual(accumulated(2,5,[(2,5,10)]),30)
        self.assertEqual(accumulated(2,5,[(2,3,30),(3,5,0)]),30)
        self.assertEqual(accumulated(2,5,[(2,3,30),(3,5,-15)]),0)
        self.assertEqual(accumulated(2,2,[]),0)
        self.near(mixed(0,2,30),(-1,3**0.5))
        self.near(mixed(0,2,-30),(1,3**0.5))
        self.near(mixed(2,0,30),(3**0.5,1))
        self.near(mixed(0,2,0),(0,2))
        self.near(mixed(0,2,90),(-2,0))
        for args in ((4,2,[]),(2,5,[]),(2,5,[(2,3,1),(4,5,1)]),
                     (2,5,[(2,4,1),(3,5,1)]),(2,5,[(2,5,True)])):
            with self.assertRaises(ValueError):
                accumulated(*args)

    def test_independent_reprojection(self):
        n=0
        for d,q,base,speeds in product(range(-2,3),range(-2,3),
            (-180,-90,0,45,105),product((-40,0,25),repeat=3)):
            delta=accumulated(1,4,[(i,i+1,w) for i,w in enumerate(speeds,1)])
            self.assertEqual(delta,sum(speeds))
            # Reconstruct using current axes, then project on the old axes.
            recent=radians(base+sum(speeds))
            stationary=complex(d,q)*rect(1,recent)
            old=radians(base)
            u,v=stationary.real,stationary.imag
            ref=(u*cos(old)+v*sin(old),u*cos(old+1.5707963267948966)+v*sin(old+1.5707963267948966))
            self.near(mixed(d,q,delta),ref)
            self.assertAlmostEqual(hypot(*ref),hypot(d,q),places=11)
            n+=1
        self.assertEqual(n,3375)


if __name__ == "__main__":
    unittest.main()
