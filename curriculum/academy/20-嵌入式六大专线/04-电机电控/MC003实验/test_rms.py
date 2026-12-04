import unittest
from math import sqrt
from rms import *
class RMS(unittest.TestCase):
    def test_sign(self): self.assertEqual(waveform([2,-2]),(2,2))
    def test_weight(self): self.assertEqual(waveform([2,0],[1,3]),(2,1))
    def test_y(self):
        p,l,pk=balanced(6,'Y','line-rms')
        self.assertEqual((p,l),(6,6))
        self.assertAlmostEqual(pk,6*sqrt(2))
    def test_delta(self):
        p,l,pk=balanced(6,'delta','line-rms')
        self.assertAlmostEqual(p,6/sqrt(3))
        self.assertAlmostEqual(l,6)
    def test_round_trip(self):
        p,l,pk=balanced(6,'delta','phase-peak')
        p2,l2,pk2=balanced(l,'delta','line-rms')
        for a,b in zip((p,l,pk),(p2,l2,pk2)): self.assertAlmostEqual(a,b)
    def test_invalid(self):
        with self.assertRaises(ValueError): balanced(6,'unknown','line-rms')
        with self.assertRaises(ValueError): waveform([2,1],[0,3])
if __name__=='__main__': unittest.main()
