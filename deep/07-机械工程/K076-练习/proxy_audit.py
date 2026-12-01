"""Synthetic planar proxy and collision masks; no real robot or validity claim."""
from fractions import Fraction as Q
import sys
import unittest

MANUAL=(-3,3,-2,2)
PARTS=((-3,3,-2,-1),(-3,-2,-1,2),(2,3,-1,2))
PROBES=(("gap",Q(0),Q(0)),("arm",Q(-5,2),Q(0)),("outside",Q(0),Q(3)),
        ("near_inner_wall",Q(15,8),Q(0)))
R=Q(1,4)

def envelope(boxes):
    if not boxes or any(x0>x1 or y0>y1 for x0,x1,y0,y1 in boxes):
        raise ValueError("invalid toy rectangle")
    return tuple(fn(b[i] for b in boxes) for i,fn in enumerate((min,max,min,max)))

def touching_xy(box,x,y,r=R):
    if r<0: raise ValueError("negative radius")
    x0,x1,y0,y1=box
    u=max(x0-x,0,x-x1)
    v=max(y0-y,0,y-y1)
    return u*u+v*v<=r*r

def eligible(a_type,a_affinity,b_type,b_affinity):
    return bool(a_type&b_affinity or b_type&a_affinity)

def cases(boxes):
    return {name:any(touching_xy(b,x,y) for b in boxes) for name,x,y in PROBES}

class Test(unittest.TestCase):
    def test_manual_extrema_not_scale_guess(self):
        self.assertEqual(envelope(PARTS),MANUAL)
        scaled=tuple(tuple(q*1000 for q in b) for b in PARTS)
        self.assertNotEqual(envelope(scaled),MANUAL)
    def test_same_bounds_opposite_gap(self):
        self.assertEqual(cases(PARTS),{"gap":False,"arm":True,"outside":False,"near_inner_wall":True})
        self.assertEqual(cases((MANUAL,)),{"gap":True,"arm":True,"outside":False,"near_inner_wall":True})
    def test_closest_corner_not_inflated_square(self):
        self.assertFalse(touching_xy((0,1,0,1),Q(6,5),Q(6,5)))
        self.assertTrue(touching_xy((0,1,0,1),Q(5,4),Q(1,2)))
    def test_directional_bit_compatibility_not_equality(self):
        self.assertTrue(eligible(1,0,2,1))
        self.assertFalse(eligible(1,0,2,0))
        self.assertFalse(eligible(0,0,2,1))
        self.assertTrue(eligible(0,2,2,0))

if __name__=="__main__":
    if sys.argv[1:]==["--test"]: unittest.main(argv=[sys.argv[0]])
    elif len(sys.argv)==1:
        print(envelope(PARTS),cases(PARTS),cases((MANUAL,)))
        print("No physical mesh or safety evidence.")
    else: sys.exit("use --test or no argument")
