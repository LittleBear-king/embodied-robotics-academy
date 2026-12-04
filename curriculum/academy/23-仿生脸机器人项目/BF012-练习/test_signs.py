import unittest
from fractions import Fraction as F
from signs import apply,solve,fixture,M,NEAR,SINGULAR

class Coupling(unittest.TestCase):
    def test_two_axis_patterns(self):
        a=fixture()
        self.assertEqual(a['same_drive'],(2,0))
        self.assertEqual(a['opposed_drive'],(0,2))
    def test_inverse_then_forward(self):
        r=solve(M,(F(3,2),F(-1,2)),3)
        self.assertEqual(r['drive'],(1,2))
        self.assertEqual(apply(M,r['drive']),(F(3,2),F(-1,2)))
    def test_bounds_on_drive_not_task_components(self):
        self.assertEqual(solve(M,(3,3),3)['state'],'out_of_bounds')
        self.assertEqual(solve(M,(2,0),2)['state'],'paper_candidate')
    def test_false_full_rank_confidence(self):
        self.assertEqual(solve(SINGULAR,(2,0),3)['state'],'singular')
        self.assertEqual(solve(NEAR,(2,0),3),{'state':'ill_conditioned','condition':F(40401,100)})
    def test_flip_raw_install(self):
        raw=(2,2)
        self.assertNotEqual(apply(M,raw),apply(M,(raw[0],-raw[1])))
