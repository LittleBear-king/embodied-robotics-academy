import unittest
from replay import *
class Replay(unittest.TestCase):
    def r(self,code,quality='valid',epoch='A'):
        return replay([Sample(0,code,quality,epoch)],MODEL,'A')[0][1:]
    def test_negative(self): self.assertEqual(self.r(4),('estimated',(-2,0)))
    def test_positive(self): self.assertEqual(self.r(6),('estimated',(0,2)))
    def test_crossing_zero(self): self.assertEqual(self.r(5),('estimated',(-1,1)))
    def test_censored(self): self.assertEqual(self.r(15),('rail-censored',None))
    def test_missing_and_epoch(self):
        self.assertEqual(self.r(None),('unobserved',None))
        self.assertEqual(self.r(5,epoch='B'),('wrong-epoch',None))
    def test_invalid(self):
        with self.assertRaises(ValueError): self.r(16)
if __name__=='__main__': unittest.main()
