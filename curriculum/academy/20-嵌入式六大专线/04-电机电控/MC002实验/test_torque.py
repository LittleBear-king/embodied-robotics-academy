import unittest
from torque import *
class Torque(unittest.TestCase):
    s=Slope(.08,'phase-peak',3,'synthetic-A')
    def test_transform(self):
        a,b=estimate(2,'phase-peak',self.s,5,.75,-1)
        self.assertAlmostEqual(a,.16)
        self.assertAlmostEqual(b,-.6)
    def test_exact_range(self):
        self.assertIsNotNone(estimate(-3,'phase-peak',self.s))
        self.assertIsNone(estimate(3.001,'phase-peak',self.s))
    def test_scope(self):
        self.assertIsNone(estimate(1,'phase-rms',self.s))
        self.assertIsNone(estimate(1,'phase-peak',Slope(.08,'phase-peak',3,'')))
    def test_bad_parameters(self):
        for gear,eta,d in [(0,.5,1),(5,1.1,1),(5,.5,0)]:
            with self.assertRaises(ValueError): estimate(1,'phase-peak',self.s,gear,eta,d)
    def test_nonfinite(self):
        with self.assertRaises(ValueError): estimate(float('nan'),'phase-peak',self.s)
    def test_zero(self):
        self.assertEqual(estimate(0,'phase-peak',self.s),(0,0))
if __name__=='__main__': unittest.main()
