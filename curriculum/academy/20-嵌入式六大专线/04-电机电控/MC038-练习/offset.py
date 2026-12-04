"""Synthetic modular code numbers. No encoder or device is accessed."""
from cmath import rect
from fractions import Fraction as F
from itertools import product
from math import cos, sin, pi, hypot
import unittest


def frame(code, zero, offset, modulus, turns):
    if any(type(x) is not int for x in (code,zero,offset,modulus,turns)):
        raise ValueError("integer synthetic codes")
    if modulus < 4 or turns < 1 or not (0 <= code < modulus and 0 <= zero < modulus):
        raise ValueError("frame domain")
    return F((turns*(code-zero+offset)) % modulus,modulus)


def compare(d,q,code,zero,offset,modulus,turns):
    clean=frame(code,zero,0,modulus,turns)
    altered=frame(code,zero,offset,modulus,turns)
    error=(altered-clean)%1
    theta=2*pi*float(error)
    c,s=cos(theta),sin(theta)
    return clean,altered,error,(d*c+q*s,-d*s+q*c)


class Lab(unittest.TestCase):
    def near(self,x,y):
        for a,b in zip(x,y):
            self.assertAlmostEqual(a,b,places=11)

    def test_gold(self):
        a,b,e,out=compare(2,0,23,1,3,24,2)
        self.assertEqual((a,b,e),(F(5,6),F(1,12),F(1,4)))
        self.near(out,(0,-2))
        self.near(compare(2,0,23,1,-3,24,2)[-1],(0,2))
        self.near(compare(0,2,23,1,3,24,2)[-1],(2,0))
        self.near(compare(2,0,23,1,12,24,2)[-1],(2,0))
        self.assertEqual(frame(9,6,0,24,2), F(1,4))
        self.assertEqual(frame(9,3,-3,24,2), F(1,4))
        for args in [(24,0,0,24,2),(1,-1,0,24,2),(0,0,False,24,2),
                     (0,0,0,3,2),(0,0,0,24,0)]:
            with self.assertRaises(ValueError):
                frame(*args)

    def test_two_path_oracle(self):
        n=0
        for c,z,b,p,d,q in product((0,1,6,12,23),(0,1,20),range(-9,10),
                                   (1,2,5),(-2,0,3),(-2,0,3)):
            a, shifted, delta, out=compare(d,q,c,z,b,24,p)
            raw=complex(d,q)*rect(1,2*pi*p*(c-z)/24)
            ref=raw*rect(1,-2*pi*p*(c-(z-b))/24)
            self.near(out,(ref.real,ref.imag))
            self.assertEqual(delta,F((b*p)%24,24))
            self.assertAlmostEqual(hypot(*out),hypot(d,q),places=11)
            self.assertEqual(frame(c,z,b+24,24,p),shifted)
            n+=1
        self.assertEqual(n,7695)


if __name__ == "__main__":
    unittest.main()
