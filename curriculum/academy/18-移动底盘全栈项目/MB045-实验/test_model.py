from fractions import Fraction as F
from itertools import product
from pathlib import Path
import json,unittest
from model import ray,clip,body

class Tests(unittest.TestCase):
    def test_examples(self):
        a=json.loads(Path(__file__).with_name('cases.json').read_text())
        rs=[ray(q,b) for _,q,b in a]
        self.assertEqual(rs,[(F(4,5),(F(4,5),4)),(F(1,2),(-2,2)),(F(3,4),(F(3,2),3)),
                             None,(0,(0,0)),(1,(0,0))])
        self.assertEqual(body(clip(*a[0][1:])),(F(5,2),F(3,2),'curvature',F(3,5)))
        self.assertEqual(body(rs[0][1]),(F(12,5),F(8,5),'curvature',F(2,3)))
        self.assertEqual(body(rs[1][1]),(0,2,'pivot',None))
        self.assertEqual(body(clip(*a[1][1:])),(1,3,'curvature',3))
        self.assertEqual(body(rs[4][1]),(0,0,'rest',None))
    def test_vertex_enumeration(self):
        choices=((-2,2),(-2,-1),(0,0),(0,1),(1,3))
        for a,b,B,C in product(range(-4,5),range(-4,5),choices,choices):
            q=(a,b); box=(B,C)
            boundary={F(0),F(1)}
            for j,w in enumerate(q):
                if w:boundary.update(F(edge,w) for edge in box[j])
            options=[t for t in boundary if 0<=t<=1 and all(l<=t*w<=h for w,(l,h) in zip(q,box))]
            expected=None if not options else (max(options),tuple(max(options)*w for w in q))
            self.assertEqual(ray(q,box),expected)
            self.assertTrue(all(l<=w<=h for w,(l,h) in zip(clip(q,box),box)))
    def test_curvature_oracle(self):
        for a,b,k in product(range(-5,6),range(-5,6),(1,2,3)):
            q=(a,b)
            rate,w=ray(q,((-k,k),(-k,k)))
            v,spin,mode,c=body(q); v2,spin2,mode2,c2=body(w)
            self.assertGreater(rate,0)
            self.assertEqual((v2,spin2),(rate*v,rate*spin))
            self.assertEqual((mode,c),(mode2,c2))
    def test_invalid(self):
        with self.assertRaises(ValueError):ray((1,1),((2,1),(0,1)))
        with self.assertRaises(ValueError):clip((2,),((0,1),(0,1)))
