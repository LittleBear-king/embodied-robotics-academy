import unittest
from missing import *
class Visibility(unittest.TestCase):
    def test_valid_zero(self): self.assertEqual(inspect([Slot(0,4,0)],1,2),[(0,'valid',0)])
    def test_short(self): self.assertEqual(inspect([Slot(0,3,9)],1,2),[(0,'short-window',None)])
    def test_path(self): self.assertEqual(inspect([Slot(0,8,9,False)],1,2),[(0,'no-path',None)])
    def test_mean_not_filled(self): self.assertEqual(stats(inspect([Slot(0,5,2),Slot(1,1,9),Slot(2,5,0)],1,2)),(2,3,2))
    def test_none(self): self.assertEqual(stats(inspect([Slot(0,0,8)],1,2)),(0,1,None))
    def test_invalid(self):
        with self.assertRaises(ValueError): inspect([Slot(0,2,1),Slot(0,2,1)],1,2)
if __name__=='__main__': unittest.main()
