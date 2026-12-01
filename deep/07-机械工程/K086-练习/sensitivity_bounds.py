"""Three invented factors and exact range witnesses, no actual engineering limits."""
from fractions import Fraction as Q
from itertools import product
import sys
import unittest

BOX=((Q(-1),Q(1)),(Q(-2),Q(2)),(Q(-2),Q(2)))

def response(x,y,z): return 10+x+y*z

def corners(box=BOX):
    if len(box)!=3 or any(lo>hi for lo,hi in box): raise ValueError("bad toy box")
    pts=list(product(*box))
    return min(map(lambda p:response(*p),pts)),max(map(lambda p:response(*p),pts))

def local_linear(x,y,z): return 10+x

def coupled(sign):
    if sign not in (-1,1): raise ValueError("declared toy relation only")
    values=[response(x,y,sign*y) for x in BOX[0] for y in (*BOX[1],Q(0))]
    return min(values),max(values)

class Tests(unittest.TestCase):
    def test_box_range_from_independent_product_bound(self):
        self.assertEqual(corners(),(5,15))
        self.assertEqual((local_linear(-1,0,0),local_linear(1,0,0)),(9,11))
    def test_central_derivative_does_not_see_interaction(self):
        h=Q(1,10)
        v=lambda x,y,z: response(x,y,z)
        self.assertEqual((v(0,h,0)-v(0,-h,0))/(2*h),0)
        self.assertEqual((v(0,h,2)-v(0,-h,2))/(2*h),2)
    def test_coupled_case_uses_interior_stationary_point(self):
        self.assertEqual(coupled(-1),(5,11))
        self.assertEqual(coupled(1),(9,15))
        self.assertEqual(max(response(x,y,-y) for x,y in product(*BOX[:2])),7)
    def test_same_scalar_different_parameters(self):
        self.assertEqual(response(0,1,1),response(1,0,2))
        self.assertNotEqual(response(0,1,2),response(1,0,3))
        self.assertEqual((response(0,1,0),response(1,0,1)),(10,11))
    def test_invalid_bounds_rejected(self):
        with self.assertRaises(ValueError): corners(((1,-1),BOX[1],BOX[2]))
        with self.assertRaises(ValueError): coupled(0)

if __name__=="__main__":
    if sys.argv[1:]==["--test"]: unittest.main(argv=[sys.argv[0]])
    elif len(sys.argv)==1:
        print("local only",(9,11),"box",corners(),"z=-y",coupled(-1),"z=y",coupled(1))
        print("All numbers are fictional; no tolerance, load, rating, test or authorization.")
    else: sys.exit("use --test or no argument")
