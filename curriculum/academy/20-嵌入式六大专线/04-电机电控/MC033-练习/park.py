"""Inert geometry, no interfaces or device access."""
from cmath import rect
from math import cos, sin, radians, isfinite, hypot
from itertools import product
import unittest


def angle(degrees):
    if type(degrees) not in (int, float) or not isfinite(degrees):
        raise ValueError("finite angle in degrees")
    return radians(degrees % 360)


def project(alpha,beta,degrees):
    theta = angle(degrees)
    c,s = cos(theta),sin(theta)
    return (alpha*c+beta*s,-alpha*s+beta*c)


def reconstruct(d,q,degrees):
    theta = angle(degrees)
    c,s = cos(theta),sin(theta)
    return d*c-q*s,d*s+q*c


class Lab(unittest.TestCase):
    def near(self,x,y):
        self.assertEqual(len(x),len(y))
        for a,b in zip(x,y):
            self.assertAlmostEqual(a,b,places=11)

    def test_anchors_and_sign(self):
        self.near(project(2,3,0),(2,3))
        self.near(project(2,3,90),(3,-2))
        self.near(project(1,0,90),(0,-1))
        self.near(project(0,1,90),(1,0))
        self.near(project(2,3,-90),(-3,2))
        self.near(reconstruct(3,-2,90),(2,3))
        self.assertGreater(project(1,0,90)[0]-project(1,0,90)[1],0)
        for a in (None,True,float('nan'),float('inf'),"90"):
            with self.assertRaises(ValueError):
                project(2,3,a)

    def test_independent_complex_and_composition(self):
        runs=0
        for a,b,t in product(range(-3,4),range(-3,4),range(-540,541,15)):
            z=complex(a,b)*rect(1,-radians(t))
            got=project(a,b,t)
            self.near(got,(z.real,z.imag))
            self.near(reconstruct(*got,t),(a,b))
            self.assertAlmostEqual(hypot(*got),hypot(a,b),places=11)
            self.near(project(*got,35),project(a,b,t+35))
            runs+=1
        self.assertEqual(runs,3577)


if __name__ == "__main__":
    unittest.main()
