import unittest
from fractions import Fraction as F
from 时基账本 import ledger,pattern,bounds,ceil
class Audit(unittest.TestCase):
    def test_period_not_tick(self):
        tick,period=ledger(24000000,2,7,1499)
        self.assertEqual((tick,period),(F(1,1500000),F(1,1000)))
        self.assertNotEqual(1499*tick,period)
    def test_zero_register(self):
        self.assertEqual(ledger(8,1,0,0),(F(1,8),F(1,8)))
    def test_neglect_path(self):
        self.assertEqual(ledger(24000000,1,7,1499)[1],F(1,2000))
    def test_pattern(self):
        seq=pattern(32768,1000,1000)
        self.assertEqual((seq.count(33),sum(seq)),(768,32768))
        self.assertEqual(seq[:125]*8,seq)
        self.assertEqual(1000*33-sum(seq),232)
        prefix=0
        for k,n in enumerate(seq,1):
            prefix+=n
            self.assertTrue(0<=F(k*32768,1000)-prefix<1)
    def test_fast_bound(self):
        tick=F(1,1500000)
        lo,hi=bounds(1500,tick,50)
        self.assertLess(lo,F(1,1000));self.assertGreater(hi,F(1,1000))
        n=ceil(F(1,1000)*(1+F(50,1000000))/tick)
        self.assertEqual(n,1501);self.assertGreaterEqual(bounds(n,tick,50)[0],F(1,1000))
    def test_invalid(self):
        with self.assertRaises(ValueError): ledger(0,1,0,0)
        with self.assertRaises(TypeError): ledger(2.0,1,0,0)
        with self.assertRaises(ValueError): pattern(100,101,10)
if __name__=='__main__': unittest.main()
