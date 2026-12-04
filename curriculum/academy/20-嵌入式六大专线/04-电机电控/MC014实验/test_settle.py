import unittest
from settle import assess
from math import exp
class Settling(unittest.TestCase):
    def test_value(self): self.assertAlmostEqual(assess(1000,1e-9,4e-6,2,8,1)[0],exp(-4))
    def test_insufficient(self): self.assertFalse(assess(1000,1e-9,4e-6,2,8,1)[-1])
    def test_boundary(self):
        params=(1000,1e-9)
        t=assess(*params,0,2,8,1)[2]
        self.assertTrue(assess(*params,t,2,8,1)[-1])
    def test_zero_step(self): self.assertEqual(assess(1000,1e-9,0,2,8,0),(0,1/256,0,True))
    def test_larger_bits(self): self.assertGreater(assess(1000,1e-9,0,2,10,1)[2],assess(1000,1e-9,0,2,8,1)[2])
    def test_bad(self):
        with self.assertRaises(ValueError): assess(0,1e-9,0,2,8,1)
if __name__=='__main__': unittest.main()
