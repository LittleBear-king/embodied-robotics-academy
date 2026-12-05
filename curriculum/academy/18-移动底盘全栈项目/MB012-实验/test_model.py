import itertools
import unittest
from fractions import Fraction as Q
from model import solve

class Tests(unittest.TestCase):
    def test_manual(self):
        p=[(0,-2),(0,2),(6,0)]
        expected={
          (1,0):('interior',(25,25,10)),
          (5,0):('interior',(5,5,50)),
          (3,1):('boundary',(0,30,30)),
          (3,2):('outside',None),
          (6,0):('boundary',(0,0,60)),
        }
        for com,want in expected.items():
            self.assertEqual(want,solve(p,com,60))
        self.assertEqual(('interior',(Q(15,2),Q(45,2),30)),solve([(0,-4),(0,4),(6,0)],(3,1),60))
    def test_independent_inverse(self):
        # Build possible normal triples FIRST. Convert their resultant
        # locations to integer numerators, then classify a rectangular grid.
        # This does not use a determinant or invert the implementation.
        count=0
        for a,b,c in ([(1,1),(3,5),(5,0)],[(0,3),(0,0),(4,1)],[(4,1),(3,3),(1,1)]):
            points=(a,b,c)
            w=7
            oracle={}
            for i in range(w+1):
                for j in range(w-i+1):
                    k=w-i-j
                    triple=(i,j,k)
                    g=tuple(sum(n*p[d] for n,p in zip(triple,points)) for d in (0,1))
                    self.assertNotIn(g,oracle)
                    oracle[g]=triple
            for g,reaction in oracle.items():
                label='boundary' if 0 in reaction else 'interior'
                self.assertEqual((label,reaction),solve([tuple(w*x for x in p) for p in points],g,w))
                count+=1
            # Project a witness outside each coordinate bounding box.
            for x,y in itertools.product((min(p[0] for p in points)*w-1,max(p[0] for p in points)*w+1),range(19)):
                self.assertEqual(('outside',None),solve([tuple(w*t for t in p) for p in points],(x,y),w))
                count+=1
        self.assertEqual(222,count)
    def test_missing_and_degenerate(self):
        self.assertEqual(('missing',None),solve([(0,1),(1,0),None],(0,0),1))
        self.assertEqual(('degenerate',None),solve([(0,1),(0,0),(0,2)],(0,0),1))
        self.assertEqual(('bad_weight',None),solve([(0,1),(1,0),(0,0)],(0,0),-1))
    def test_coordinate_equivalence(self):
        p=[(0,-2),(0,2),(6,0)]
        for g in itertools.product(range(-3,9),range(-6,6)):
            status,n=solve(p,g,60)
            f=lambda x:(x[1]+2,-x[0]+5)
            self.assertEqual((status,n),solve(list(map(f,p)),f(g),60))
            self.assertEqual((status,None if n is None else (n[2],n[0],n[1])),solve([p[2],p[0],p[1]],g,60))
