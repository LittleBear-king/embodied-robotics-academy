import unittest
from fractions import Fraction
from dataclasses import replace
from drift import Snap,estimate,table
class Tests(unittest.TestCase):
    def setUp(self):
        self.a=Snap(0,0,0,0,1000);self.b=Snap(0,5,240024,240000,1024)
    def test_sign_and_units(self):
        self.assertEqual(estimate(self.a,self.b), (Fraction(240024,5),48000,100))
        self.assertEqual(estimate(self.a,replace(self.b,capture=239976,queued=976))[2],-100)
    def test_counter_offsets_cancel(self):
        from fractions import Fraction
        a,b=[replace(s,capture=s.capture+90,playback=s.playback+30) for s in (self.a,self.b)]
        self.assertEqual(estimate(a,b),(Fraction(240024,5),48000,100))
    def test_not_cross_gap(self):
        for b in (replace(self.b,event='xrun'),replace(self.b,segment=1)):
            with self.assertRaises(ValueError):estimate(self.a,b)
    def test_check_mass_balance(self):
        with self.assertRaises(ValueError):estimate(self.a,replace(self.b,queued=1023))
    def test_reject_bad_time_or_counter(self):
        for b in (replace(self.b,seconds=0),replace(self.b,playback=0)):
            with self.assertRaises(ValueError):estimate(self.a,b)
    def test_table(self):self.assertEqual(len(list(table())),19)
if __name__=='__main__':unittest.main()
