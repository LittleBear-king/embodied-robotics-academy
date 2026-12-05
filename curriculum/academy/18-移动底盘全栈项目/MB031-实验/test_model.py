import unittest
from fractions import Fraction as F
from itertools import product
import json
from pathlib import Path
from model import convert, inverse, box

class Tests(unittest.TestCase):
    def test_contact_constraint_grid(self):
        for v,w,b in product(range(-4,5),range(-4,5),map(F,('1/4','2/5','2'))):
            v,w=F(v,5),F(w,7)
            l,r=inverse(v,w,b)
            mid,left=convert(l,r,b,(0,b/2))
            _,right=convert(l,r,b,(0,-b/2))
            self.assertEqual(mid,(v,0,w))
            self.assertEqual((left[0],right[0]),(l,r))
            self.assertEqual((left[1],right[1]),(0,0))
            # Algebraically independent pairwise squared identity.
            self.assertEqual(2*(v**2+(w*b/2)**2),l*l+r*r)
    def test_inverse_by_effects(self):
        for d,e,b in product(range(-5,6),range(-5,6),(F(1,4),F(2,5),F(1))):
            l,r=F(d,7),F(e,7)
            center, front=convert(l,r,b,(b/2,0))
            self.assertEqual(center[0]+front[1],r)
            self.assertEqual(center[0]-front[1],l)
            self.assertEqual(inverse(center[0],center[2],b),(l,r))
    def test_corners(self):
        for a,c in product(range(-2,3),repeat=2):
            b=F(3,4)
            L,R=(F(a),F(a+1)),(F(c),F(c+2))
            points=[convert(l,r,b)[0] for l,r in product(L,R)]
            self.assertEqual(box(L,R,b),
                tuple((min(p[i] for p in points),max(p[i] for p in points)) for i in (0,2)))
    def test_fixed_cards(self):
        book=json.loads(Path(__file__).with_name('cases.json').read_text())
        want=[((1,0,0),(1,0,0)),((0,0,1),(-1,1,1)),
              ((F(2,5),0,1),(F(7,20),F(1,10),1)),
              ((F(2,5),0,-1),(F(9,20),F(-1,10),-1))]
        self.assertEqual([convert(a,b,d,p) for _,a,b,d,p in book['wheels']],want)
        self.assertEqual([box(a,b,d) for _,a,b,d in book['boxes']],
            [((1,F(5,2)),(0,F(3,2))),((1,2),(F(-1,2),F(1,2)))])
    def test_reject(self):
        for b in (0,-1):
            with self.assertRaises(ValueError):
                convert(1,2,b)
            with self.assertRaises(ValueError):
                inverse(1,2,b)
            with self.assertRaises(ValueError):
                box((0,1),(0,1),b)
        with self.assertRaises(ValueError):
            box((1,0),(0,1),1)
