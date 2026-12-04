import unittest
from math import exp
from plant import *
class CurrentPlant(unittest.TestCase):
    def test_equilibrium(self):
        self.assertEqual(Plant(2,1,.25).step(2,6,2),2)
    def test_analytic(self):
        self.assertAlmostEqual(trace(Plant(2,1,.25),0,[(6,2)]*4)[-1],2*(1-exp(-2)))
    def test_emf_sign(self):
        self.assertLess(Plant(2,1,.25).step(0,1,2),0)
    def test_euler_overshoot(self):
        p=Plant(2,1,.75)
        self.assertGreater(p.step(0,6,2,'euler'),2)
        self.assertLess(p.step(0,6,2),2)
    def test_euler_instability(self):
        self.assertGreater(abs(trace(Plant(2,1,1.25),1,[(0,0)]*3,'euler')[-1]),1)
    def test_invalid(self):
        with self.assertRaises(ValueError): Plant(2,0,.1)
        with self.assertRaises(ValueError): Plant(2,1,.1).step(0,1,1,'no')
if __name__=='__main__': unittest.main()
