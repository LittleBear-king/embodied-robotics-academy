import unittest
from fractions import Fraction as F
from negotiate import Mode,MODES,choose,metrics,table
class Tests(unittest.TestCase):
    def test_exact(self):self.assertEqual(choose(MODES[0]),(MODES[0],'exact'))
    def test_marginals_do_not_form_cartesian(self):
        self.assertEqual(choose(Mode(44100,2,'S16_LE',240,960)),(None,'no-compatible-tuple'))
    def test_adjust_period(self):
        self.assertEqual(choose(Mode(44100,2,'S16_LE',240,960),allow_period=True),(MODES[2],'adjusted'))
    def test_adjust_rate(self):
        self.assertEqual(choose(Mode(47999,2,'S16_LE',240,960),allow_rate=True),(MODES[0],'adjusted'))
    def test_never_change_channels_or_fmt(self):
        self.assertIsNone(choose(Mode(48000,3,'S16_LE',240,960),allow_rate=True,allow_period=True)[0])
        self.assertIsNone(choose(Mode(48000,2,'S24_3LE',240,960),allow_rate=True,allow_period=True)[0])
    def test_units_from_effective(self):
        self.assertEqual(metrics(MODES[2]),(4,F(10),F(40)))
        self.assertEqual(metrics(MODES[4]),(8,F(10),F(40)))
    def test_table(self):self.assertEqual(len(list(table())),6)
if __name__=='__main__':unittest.main()
