import unittest
from angle import *
class AngleTests(unittest.TestCase):
    def test_four(self): self.assertEqual(electrical(F(3,4),4,1,F(1,8)),(F(25,8),F(1,8)))
    def test_negative(self): self.assertEqual(electrical(F(1,8),2,-1),(F(-1,4),F(3,4)))
    def test_sector(self): self.assertEqual(inverse_candidates(F(1,8),4,1,F(1,8)),(0,F(1,4),F(1,2),F(3,4)))
    def test_inverse_directions(self):
        for sign in (-1,1):
            for m in inverse_candidates(F(2,3),7,sign,F(1,6)):
                self.assertEqual(electrical(m,7,sign,F(1,6))[1],F(2,3))
    def test_wrap_at_one(self): self.assertEqual(electrical(F(1,3),3),(1,0))
    def test_bad(self):
        for p in (0,-3,2.5,True):
            with self.assertRaises(ValueError): electrical(0,p)
if __name__=='__main__': unittest.main()
