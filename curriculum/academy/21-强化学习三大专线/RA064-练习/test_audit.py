from fractions import Fraction as F
from itertools import permutations, product
from collections import Counter
import unittest
from audit import OLD,ROWS,slope,term,run

def enumerate_integers(order):
    # Independent model: p=n/30; same fixed old=15/30; breakpoints 12/30,18/30.
    n=15
    for k in order:
        if k=='a':
            n+=4 if n<18 else 0
        elif k=='b':
            n-=2 if n>12 else 0
        elif k=='c':
            n-=6 if n>12 else 0
        elif k=='d':
            n+=4 if n<18 else 0
        else:
            raise ValueError(k)
    return F(n,30)

class Audit(unittest.TestCase):
    def test_seed_witnesses(self):
        for keys,expected in [('abcd',[19,17,11,15]),('adbc',[19,19,17,11]),('cbad',[9,9,13,17])]:
            self.assertEqual([z[-1] for z in run((tuple(keys),))], [F(n,30) for n in expected])
    def test_exact_enum(self):
        count=Counter()
        for keys in permutations(ROWS):
            want=enumerate_integers(keys)
            self.assertEqual(run((keys,))[-1][-1],want)
            count[want]+=1
        self.assertEqual(count,{F(1,2):18,F(11,30):4,F(17,30):2})
    def test_slope_from_value_away_from_knots(self):
        d=F(1,3000)
        for key, n in product(ROWS, range(3,28)):
            if n not in (12,18):
                p=F(n,30)
                self.assertEqual((term(p+d, OLD,key)-term(p-d,OLD,key))/(2*d),slope(p,OLD,key))
    def test_knot_documented_convention(self):
        for key,n in [('a',18),('b',12),('c',12),('d',18)]:
            self.assertEqual(slope(F(n,30),OLD,key),0)
    def test_reuse_old_unchanged(self):
        trace=run((('ab','cd'),('ad','bc')))
        self.assertTrue(all(z[2]==OLD for z in trace))
        self.assertEqual([z[-1] for z in trace],[F(8,15), OLD,F(19,30),OLD])
        self.assertEqual(run((('ab','cd'),),True)[-1][-1],F(209,420))
    def test_weighted_gradients(self):
        self.assertEqual((3*F(-4,3)+4)/4,0)
        self.assertEqual((F(-4,3)+4)/2,F(4,3))
        self.assertEqual(run((('abcd',),))[-1][-1],OLD)
    def test_identity_contract(self):
        for parts in [('ab','c'),('ab','bd'),('ab','','cd'),('ax','cd')]:
            with self.assertRaises(ValueError):
                run((parts,))
if __name__=='__main__':
    unittest.main()
