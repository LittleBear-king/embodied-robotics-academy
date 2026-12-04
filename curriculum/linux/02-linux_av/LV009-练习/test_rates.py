from fractions import Fraction as F
from rates import *
import unittest
class Tests(unittest.TestCase):
    def test_not_decimal_29_97(self):
        self.assertNotEqual(RATES['30000/1001'],F('29.97'))
    def test_integer_fraction_drift(self):
        self.assertEqual(elapsed(108000,RATES['30000/1001'])-elapsed(108000,RATES['30']),F(18,5))
    def test_90k_exact(self):
        self.assertEqual(cumulative_pts(1000,RATES['30000/1001']),3003000)
    def test_alternating_intervals(self):
        p=[cumulative_pts(i,RATES['60000/1001']) for i in range(5)]
        self.assertEqual([b-a for a,b in zip(p,p[1:])],[1502,1501,1502,1501])
    def test_repeat_rounding_drifts(self):
        r=RATES['24000/1001']
        self.assertEqual((cumulative_pts(4,r),bad_step_pts(4,r)),(15015,15016))
        self.assertEqual(bad_step_pts(108000,r)-cumulative_pts(108000,r),27000)
    def test_start_and_length_not_equal(self):
        self.assertEqual(elapsed(0,RATES['30']),0)
        self.assertEqual(elapsed(3,RATES['30'])-elapsed(2,RATES['30']),F(1,30))
    def test_invalid(self):
        with self.assertRaises(ValueError):elapsed(-1,RATES['30'])
        with self.assertRaises(ValueError):cumulative_pts(1,RATES['30'],0)
    def test_rows(self): self.assertEqual(len(list(table())),29)
if __name__=='__main__':unittest.main()
