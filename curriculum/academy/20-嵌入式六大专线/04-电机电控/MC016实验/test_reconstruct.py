import unittest
from reconstruct import *
class Reconstruction(unittest.TestCase):
    a=Sample('a',0,F(2)); b=Sample('b',0,F(-1))
    def test_normal(self): self.assertEqual(estimate([self.a,self.b]),('estimated',('c',-1)))
    def test_missing(self): self.assertEqual(estimate([self.a,Sample('b',0,0,False)]),('missing',None))
    def test_skew(self): self.assertEqual(estimate([self.a,Sample('b',1,-1)])[0],'unaligned')
    def test_assumption(self): self.assertEqual(estimate([self.a,self.b],zero_sum_certified=False)[0],'missing-assumption')
    def test_residual(self): self.assertEqual(residual([self.a,self.b,Sample('c',0,F(-3,4))]),F(1,4))
    def test_duplicates(self):
        with self.assertRaises(ValueError): estimate([self.a,self.a])
if __name__=='__main__': unittest.main()
