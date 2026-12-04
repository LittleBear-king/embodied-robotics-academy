import unittest,math
from quantize import encode,report,cases
class Tests(unittest.TestCase):
    def test_positive_negative_rails_differ(self):
        self.assertEqual(encode(-1,8),(-128,-1,False))
        self.assertEqual(encode(1,8),(127,127/128,True))
    def test_tie_rule(self):
        self.assertEqual(encode(-1/256,8)[0],0)
        self.assertEqual(encode(1/256,8)[0],1)
    def test_small_values_merge(self):
        self.assertEqual(encode(0.001,8),encode(0.002,8))
    def test_error_bound_for_nonoverload(self):
        q=cases()['normal8']
        self.assertEqual(q['overloads'],0)
        self.assertLessEqual(max(abs(r[1]-r[3]) for r in q['rows']),1/256)
    def test_bits_and_gain_controls(self):
        c=cases()
        self.assertGreater(c['normal12']['sqnr_db']-c['normal8']['sqnr_db'],20)
        self.assertGreater(c['normal8']['sqnr_db'],c['quiet8']['sqnr_db'])
        self.assertGreater(c['over8']['overloads'],0)
        self.assertGreater(c['over8']['error_rms'],c['normal8']['error_rms']*10)
    def test_zero_not_magic_db(self):
        self.assertIsNone(report([0,0],8)['sqnr_db'])
        with self.assertRaises(ValueError):encode(math.inf,8)
if __name__=='__main__':unittest.main()
