"""Exact relative-degree witnesses for a synthetic double integrator."""
from fractions import Fraction as F
import sys
import unittest


def directional(grad, direction):
    return sum(a*b for a,b in zip(grad,direction,strict=True))


def squared_chain(x,v):
    f=(v,F(0)); g=(F(0),F(1))
    dh=(2*x,F(0)); dlf=(2*v,2*x)
    return directional(dh,g),directional(dh,f),directional(dlf,g),directional(dlf,f)


def trajectory_coefficients(x,v,u):
    # Independently multiply the exact position polynomial by itself.
    q=[x,v,u/2]
    return [sum(q[i]*q[j] for i in range(3) for j in range(3) if i+j==k)
            for k in range(5)]


def inverse(x,v,w,minimum):
    if minimum<=0:
        raise ValueError("positive domain threshold required")
    if abs(2*x)<minimum:
        return None
    return (w-2*v*v)/(2*x)


def normal_coordinates(x,v):
    return x*x,2*x*v


class Evidence(unittest.TestCase):
    def test_lie_chain_matches_exact_time_polynomial(self):
        for x,v,u in ((2,3,1),(-2,3,1),(0,3,-2),(1,0,0)):
            x,v,u=map(F,(x,v,u))
            gh,lf,glf,lff=squared_chain(x,v)
            p=trajectory_coefficients(x,v,u)
            self.assertEqual(gh,0)
            self.assertEqual(lf,p[1])
            self.assertEqual(lff+glf*u,2*p[2])
            self.assertEqual(glf,2*x)

    def test_point_only_third_and_fourth_are_not_uniform_degree(self):
        p=trajectory_coefficients(F(0),F(2),F(3))
        self.assertEqual(2*p[2],8)
        self.assertEqual(6*p[3],36)
        r=trajectory_coefficients(F(0),F(0),F(3))
        self.assertEqual(r[:4],[0]*4)
        self.assertEqual(24*r[4],54)
        for x in (F(-1,10000),F(1,10000)):
            self.assertNotEqual(squared_chain(x,F(0))[2],0)

    def test_inverse_domain_and_rising_effort(self):
        values=[inverse(x,F(1),F(3),F(1,500))
                for x in (F(1),F(1,10),F(1,100),F(1,1000))]
        self.assertEqual(values,[F(1,2),F(5),F(50),F(500)])
        self.assertIsNone(inverse(F(0),F(1),F(3),F(1,500)))
        self.assertIsNone(inverse(F(1,1001),F(1),F(3),F(1,500)))
        for x,u in zip((F(1),F(1,10),F(1,100),F(1,1000)),values):
            self.assertEqual(2+2*x*u,3)

    def test_local_coordinate_inverse_is_not_global(self):
        self.assertEqual(normal_coordinates(F(2),F(3)),
                         normal_coordinates(F(-2),F(-3)))
        self.assertEqual(normal_coordinates(F(0),F(2)),(0,0))
        self.assertEqual(normal_coordinates(F(0),F(70)),(0,0))
        self.assertNotEqual((2*F(2))**2,0)

    def test_linear_unit_direction_baseline(self):
        for x,v in ((0,0),(0,2),(-2,5)):
            self.assertEqual(directional((1,0),(v,0)),v)
            self.assertEqual(directional((0,1),(0,1)),1)


if __name__=="__main__":
    if sys.argv[1:]==["--demo"]:
        for x in (F(1),F(1,10),F(1,100),F(1,1000),F(0),F(-1)):
            print("x",x,"chain",squared_chain(x,F(1)),
                  "inverse",inverse(x,F(1),F(3),F(1,500)))
    else:
        unittest.main()
