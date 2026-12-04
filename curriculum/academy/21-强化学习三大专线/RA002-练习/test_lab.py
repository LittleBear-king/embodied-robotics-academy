import unittest
from fractions import Fraction as F
from lab import *
class DecisionTest(unittest.TestCase):
    def test_conditional(self):
        self.assertEqual([F(sum(outcome(c,a,u) for u in range(8)),8) for c,a in product(CTX,ACT)],
                         [F(3,2),F(13,4),F(1),F(-1,2)])
    def test_expected(self):
        self.assertEqual([expectation(n) for n in ('always_hold','always_advance','fair','context')],
                         [F(5,4),F(11,8),F(21,16),F(17,8)])
    def test_mixture(self):
        h,a,f=(distribution(n) for n in ('always_hold','always_advance','fair'))
        self.assertEqual(f,{k:(h.get(k,0)+a.get(k,0))/2 for k in {*h,*a}})
    def test_boundary(self):
        self.assertEqual([outcome('quiet','advance',u) for u in (6,7)],[4,-2])
        self.assertEqual([outcome('noisy','hold',u) for u in (3,4)],[2,0])
    def test_pairing(self):
        m,v=contrast(True); n,w=contrast(False)
        self.assertEqual(m,n);self.assertEqual(m,F(7,8));self.assertLess(v,w)
    def test_replay(self):
        self.assertEqual(sample('fair'),sample('fair',reverse=True,aux=True))
        self.assertEqual({k:(c,u) for k,(c,_,u,_) in sample('fair').items()},
                         {k:(c,u) for k,(c,_,u,_) in sample('context').items()})
    def test_invalid(self):
        for bad in (-1,8,True,2.0):
            with self.assertRaises(ValueError):outcome('noisy','hold',bad)
        with self.assertRaises(ValueError):policy('bogus','quiet',2)
