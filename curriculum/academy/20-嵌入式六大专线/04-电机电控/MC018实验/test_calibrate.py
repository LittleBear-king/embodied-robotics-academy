import unittest
from calibrate import *
class Calibration(unittest.TestCase):
    def rows(self,xs): return [Row(i,'A','session',x,'synthetic-zero-stable') for i,x in enumerate(xs)]
    def test_value(self): self.assertEqual(offset(self.rows([99,100,100]),'A','session'),('estimated',F(299,3),3))
    def test_spread(self): self.assertEqual(offset(self.rows([99,100,103]),'A','session'),('unstable',None,3))
    def test_band_epoch(self):
        for b,e in [('B','session'),('A','other')]: self.assertEqual(offset(self.rows([99,100,100]),b,e),('insufficient',None,0))
    def test_state(self): self.assertEqual(offset([*self.rows([99,100]),Row(2,'A','session',100,'unknown')],'A','session'),('insufficient',None,2))
    def test_duplicate(self):
        with self.assertRaises(ValueError): offset(self.rows([99])+self.rows([99]),'A','session')
    def test_boundary(self): self.assertEqual(offset(self.rows([99,100,101]),'A','session')[0],'estimated')
if __name__=='__main__': unittest.main()
