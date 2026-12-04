import unittest
from fractions import Fraction as F
from sync import FRAMES,RATE,anchors,errors,table
class Tests(unittest.TestCase):
    def test_hand_anchor(self):self.assertEqual(anchors(5),(8008,15015))
    def test_exact(self):
        for n in FRAMES:self.assertEqual(errors(n)[2],0)
    def test_rate_failure(self):
        self.assertEqual(errors(108000,F(30))[2],F(-18,5))
    def test_constant_offset(self):
        self.assertEqual([errors(n,start=F(1,20))[2] for n in FRAMES],[F(1,20)]*len(FRAMES))
    def test_stereo_error(self):self.assertEqual(errors(5,channels_as_time=2)[2],F(-1001,6000))
    def test_refuse_inexact_anchor(self):
        for n in (1,-5):
            with self.assertRaises(ValueError):anchors(n)
    def test_count(self):self.assertEqual(len(list(table())),25)
if __name__=='__main__':unittest.main()
