import unittest
from shunt import *
class Shunt(unittest.TestCase):
    def map(self,n): return map_current(n,4,'3','1','10','0.02')
    def test_zero(self): self.assertEqual(self.map(5),('synthetic',0))
    def test_signs(self): self.assertEqual((self.map(4)[1],self.map(6)[1]),(-1,1))
    def test_rails(self):
        for x in (0,15): self.assertEqual(self.map(x),('rail-censored',None))
    def test_gain(self): self.assertEqual(map_current(6,4,'3','1','20','0.02')[1],F(1,2))
    def test_bad_scale(self):
        with self.assertRaises(ValueError): map_current(6,4,'3','1','10',0)
    def test_outside(self):
        with self.assertRaises(ValueError): self.map(16)
if __name__=='__main__': unittest.main()
