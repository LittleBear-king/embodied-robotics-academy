import unittest
from fractions import Fraction as Q
from sweep import NP,NS,NR,phases,TRACES,circular_distance,classify


class SweepTests(unittest.TestCase):
    def test_layout_and_phase_compatibility(self):
        self.assertEqual(NR,NS+2*NP)
        for t in (Q(0),Q(1,7),Q(1,2),Q(1)):
            self.assertEqual(phases(t),tuple((NR*t-Q(NS*i,3))%1 for i in range(3)))
            self.assertEqual(phases(t),phases(t+1))
        self.assertEqual(phases(0),(0,Q(2,3),Q(1,3)))
        with self.assertRaises(ValueError):
            phases(0,4)

    def test_wraparound_and_no_duplicate_endpoints(self):
        self.assertEqual(circular_distance(".997",0),Q(".003"))
        self.assertEqual(circular_distance(".001",".997"),Q(".004"))
        for tr in TRACES:
            self.assertEqual(tr.g(0),tr.g(1))
            self.assertEqual(tr.g(tr.center_turn),tr.base_um-tr.depth_um)

    def test_coarse_grid_misses_but_refuses_local_clash(self):
        result=classify(TRACES[1],20)
        self.assertEqual(result["sampled_min"],12)
        self.assertEqual(result["status"],"insufficient_resolution")
        self.assertEqual(classify(TRACES[1],500)["status"],"negative_witness")

    def test_known_positive_can_be_unresolved_at_coarse_grid(self):
        tr=TRACES[2]
        self.assertEqual(tr.g(tr.center_turn),2)
        self.assertEqual(classify(tr,20)["status"],"insufficient_resolution")
        self.assertEqual(classify(tr,4000)["status"],"bounded_above_margin")

    def test_lipschitz_lower_bound_under_independent_dense_probe(self):
        for tr in TRACES:
            for n in (20,500,4000):
                lo=classify(tr,n)["continuous_lower"]
                self.assertTrue(all(lo<=tr.g(Q(i,601)) for i in range(601)))

    def test_strict_margin_and_demo_input_guard(self):
        self.assertEqual(classify(TRACES[0],20,margin=Q("9.7"))["status"],"insufficient_resolution")
        self.assertEqual(classify(TRACES[0],20)["status"],"bounded_above_margin")
        with self.assertRaises(ValueError):
            classify(TRACES[0],3)
