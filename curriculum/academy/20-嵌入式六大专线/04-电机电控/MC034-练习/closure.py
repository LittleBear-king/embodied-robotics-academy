"""Pure plane geometry; no file access, devices or external commands."""
from itertools import product
from math import cos, sin, radians, hypot, isfinite
import unittest


def frame(t):
    if type(t) not in (int,float) or not isfinite(t):
        raise ValueError("angle in degrees")
    theta = radians(t % 360)
    return cos(theta),sin(theta)


def project(x,y,t):
    c,s = frame(t)
    return c*x+s*y,c*y-s*x


def reconstruct(d,q,t):
    c,s = frame(t)
    return c*d-s*q,s*d+c*q


def error(x,y,source_theta,recovery_theta):
    u,v = reconstruct(*project(x,y,source_theta),recovery_theta)
    return u-x,v-y


class Lab(unittest.TestCase):
    def near(self,a,b):
        for x,y in zip(a,b):
            self.assertAlmostEqual(x,y,places=11)

    def test_gold(self):
        self.near(project(2,3,90),(3,-2))
        self.near(reconstruct(3,-2,90),(2,3))
        self.near(reconstruct(3,-2,0),(3,-2))
        self.near(reconstruct(3,-2,-90),(-2,-3))
        self.near(error(2,3,90,-90),(-4,-6))
        self.near(error(2,3,90,450),(0,0))
        # A pair with the opposite convention closes, but its forward anchor fails.
        wrong = reconstruct(2,3,90)
        self.near(wrong,(-3,2))
        self.near(project(*wrong,90),(2,3))
        self.assertNotEqual(round(wrong[0]),3)
        for angle in (True,None,float("inf"),float("nan"),"90"):
            with self.assertRaises(ValueError):
                reconstruct(1,2,angle)

    def test_independent_axis_walk(self):
        n=0
        for x,y,k,j in product(range(-4,5),range(-4,5),range(-4,5),range(-2,3)):
            expected_x,expected_y=x,y
            for _ in range((j-k)%4):
                expected_x,expected_y=-expected_y,expected_x
            self.near(reconstruct(*project(x,y,90*k),90*j),(expected_x,expected_y))
            self.near(project(*reconstruct(x,y,90*k),90*k),(x,y))
            n+=1
        self.assertEqual(n,3645)

    def test_chord_check(self):
        n=0
        for x,y,t,dt in product(range(-2,3),range(-2,3),range(-120,121,30),(-180,-35,0,35,180)):
            expected=2*hypot(x,y)*abs(sin(radians(dt)/2))
            self.assertAlmostEqual(hypot(*error(x,y,t,t+dt)),expected,places=11)
            n+=1
        self.assertEqual(n,1125)


if __name__ == "__main__":
    unittest.main()
