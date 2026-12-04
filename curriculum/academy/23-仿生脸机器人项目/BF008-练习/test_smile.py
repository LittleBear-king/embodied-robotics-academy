import unittest
from fractions import Fraction as F
from smile import compare_frames,cases,check
class Contract(unittest.TestCase):
    def setUp(self):
        self.a,self.f=cases()
    def test_signed_displacement(self):
        x=compare_frames(self.a,self.f['bilateral'])
        self.assertEqual(x['left_out'],(F(9,5),F(11,5)))
        self.assertEqual(x['left_out'],x['right_out'])
    def test_aggregate_hides_asymmetry(self):
        a=compare_frames(self.a,self.f['bilateral'])
        b=compare_frames(self.a,self.f['one_sided_same_total'])
        self.assertEqual(a['left_out'][0]+a['right_out'][0],b['left_out'][0]+b['right_out'][0])
        self.assertEqual(check(b['right_out'],F(17,10),F(23,10)),'contradicted')
    def test_crossing_is_unknown(self):
        out=compare_frames(self.a,self.f['right_uncertain'])
        self.assertEqual(check(out['right_out'],F(17,10),F(23,10)),'unknown')
    def test_gap_is_not_lift(self):
        a=compare_frames(self.a,self.f['bilateral'])
        b=compare_frames(self.a,self.f['open_not_lifted'])
        self.assertEqual(a['gap'],b['gap'])
        self.assertNotEqual(a['left_up'],b['left_up'])
    def test_wrong_reference(self):
        for k in ('wrong_reference','no_projection_bound'):
            self.assertIsNone(compare_frames(self.a,self.f[k]))
    def test_touching_ranges(self):
        self.assertEqual(check((1,2),2,3),'unknown')
        self.assertEqual(check((2,2),2,3),'compatible')
