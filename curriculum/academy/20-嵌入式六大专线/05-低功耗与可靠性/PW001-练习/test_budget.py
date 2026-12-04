import unittest
from fractions import Fraction as F
from budget import Segment, direct, estimate_upstream, fixture

class Test(unittest.TestCase):
    def test_unit_witness(self):
        r=direct([Segment('one',1000,1000,1000)])
        self.assertEqual(r['energy_J'],1)
        self.assertEqual(r['energy_mWh'],F(5,18))
        self.assertEqual(r['charge_mAh'],F(5,18))
    def test_duty_and_peak_disagree(self):
        base,retry,_=fixture()
        b=direct(base); r=direct(retry)
        self.assertEqual(b['average_mA'],F(69,20))
        self.assertEqual(b['peak_mA'],r['peak_mA'])
        self.assertGreater(r['energy_J'],b['energy_J'])
    def test_wrong_product_of_means(self):
        _,_,v=fixture(); r=direct(v)
        self.assertEqual(r['average_mW'],265)
        self.assertNotEqual(r['average_mW'],r['average_mA']*4)
    def test_conversion_energy_balance(self):
        base,*_=fixture()
        policy=F(4,5)
        up=direct(estimate_upstream(base,12000,policy,F(1,10)))
        self.assertEqual(up['average_mW'],direct(base)['average_mW']/policy+F(6,5))
    def test_duplicate_rejected(self):
        with self.assertRaises(ValueError):
            direct([Segment('one',1000,1000,1000)]*2)
    def test_bad_efficiency(self):
        with self.assertRaises(ValueError):
            estimate_upstream(fixture()[0],12000,F(11,10),0)
