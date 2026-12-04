import unittest
from itertools import product
from fractions import Fraction

from model import load, bracket, estimate

D = load()
KEY, A = D["identity"], D["anchors"]

class Tests(unittest.TestCase):
    def test_fixed(self):
        self.assertEqual(bracket(D["pair"]),(6,15))
        self.assertEqual(estimate(KEY,KEY,A,Fraction(1,100),310,327),
                         ("after",(Fraction(29,10),Fraction(181,10))))
        self.assertEqual(estimate(KEY,KEY,A,Fraction(1,100),300,314),("unresolved",(0,15)))
        self.assertEqual(estimate(KEY,KEY,A,0,300,298),("before",(-16,-1)))
        self.assertEqual(estimate(KEY,KEY,[],0,300,314),("unknown",None))
        self.assertEqual(estimate(KEY[:2]+["segment-2",KEY[3]],KEY,A,0,300,314),("foreign",None))
        self.assertEqual(estimate(KEY,KEY,[(0,0,1),(1,3,4)],1,1,1),("conflict",None))
        for pair in [(2,3,4,1),(1,4,3,6),(0,10,20,5),(0,False,0,1)]:
            with self.assertRaises(ValueError):
                bracket(pair)

    def test_pair_grid(self):
        for off,a,b,service in product(range(-5,6),range(6),range(6),range(6)):
            pair = (50,50+a+off,50+a+service+off,50+a+service+b)
            lo,hi = bracket(pair)
            admissible = [s for s in range(-20,21)
                          if pair[1]-s >= pair[0] and pair[2]-s <= pair[3]]
            self.assertEqual((lo,hi),(min(admissible),max(admissible)))
            self.assertIn(off,admissible)
            self.assertEqual(Fraction(lo+hi,2)-off,Fraction(a-b,2))

    def test_interval_grid(self):
        for u,v,h,g,r in product(range(-2,3),range(-2,3),range(5),range(-2,9),range(3)):
            anchors = [(0,u,u+1),(4,v,v+1)]
            possible = [s for s in range(-15,16)
                        if all(any(abs(s-b)<=r*abs(h-a) for b in range(lo,hi+1))
                               for a,lo,hi in anchors)]
            actual = estimate(KEY,KEY,anchors,r,h,g)
            if not possible:
                self.assertEqual(actual,("conflict",None))
            else:
                deltas = [g-h-s for s in possible]
                tags = set((d>0)-(d<0) for d in deltas)
                label = "after" if tags=={1} else "before" if tags=={-1} else "unresolved"
                self.assertEqual(actual,(label,(min(deltas),max(deltas))))
            self.assertEqual(estimate(KEY,KEY,anchors[::-1],r,h,g),actual)

if __name__ == "__main__":
    unittest.main()
