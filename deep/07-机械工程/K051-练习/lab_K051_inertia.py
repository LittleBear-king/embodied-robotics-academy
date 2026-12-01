"""Exact planar point mass thought experiment, never drives any object."""
from fractions import Fraction as Q
import unittest


def sum_inertia(points,axis):
    if not points or any(m <= 0 for m,x,y in points):
        raise ValueError("bad point cloud")
    ax,ay=axis
    return sum(m*((x-ax)**2+(y-ay)**2) for m,x,y in points)


def center(points):
    mass=sum(m for m,x,y in points)
    if mass <= 0 or any(m<=0 for m,x,y in points):
        raise ValueError("bad masses")
    return mass,Q(sum(m*x for m,x,y in points),mass),Q(sum(m*y for m,x,y in points),mass)


def shift(points,axis):
    m,x,y=center(points)
    ax,ay=axis
    return sum_inertia(points,(x,y))+m*((x-ax)**2+(y-ay)**2)


NEAR=((1,0,0),(1,1,0),(1,2,0))
FAR=((1,0,0),(1,1,0),(1,4,0))


class Checks(unittest.TestCase):
    def test_equal_mass_different_inertia(self):
        self.assertEqual(center(NEAR),(3,1,0))
        self.assertEqual(center(FAR),(3,Q(5,3),0))
        self.assertEqual(sum_inertia(NEAR,(0,0)),5)
        self.assertEqual(sum_inertia(FAR,(0,0)),17)
        self.assertEqual(2*sum_inertia(NEAR,(0,0)),10)
        self.assertEqual(2*sum_inertia(FAR,(0,0)),34)

    def test_com_and_shift(self):
        self.assertEqual(sum_inertia(NEAR,(1,0)),2)
        self.assertEqual(sum_inertia(FAR,(Q(5,3),0)),Q(26,3))
        for p in (NEAR,FAR):
            for axis in ((0,0),(2,1),(-1,3)):
                self.assertEqual(sum_inertia(p,axis),shift(p,axis))

    def test_center_shift_not_pair_of_arbitrary_axes(self):
        exact=sum_inertia(NEAR,(3,0))
        wrong=sum_inertia(NEAR,(2,0))+3*(3-2)**2
        self.assertEqual(exact,14)
        self.assertEqual(wrong,8)

    def test_hollow_like_same_com_not_same_inertia(self):
        a=((1,-1,0),(1,1,0))
        b=((1,-2,0),(1,2,0))
        self.assertEqual(center(a),center(b))
        self.assertEqual(sum_inertia(b,(0,0)),4*sum_inertia(a,(0,0)))

    def test_invalid(self):
        for p in ((),((-1,0,0),),( (1,0,0),(-1,1,0))):
            with self.assertRaises(ValueError):
                shift(p,(0,0))


if __name__=="__main__":
    unittest.main(verbosity=2)
