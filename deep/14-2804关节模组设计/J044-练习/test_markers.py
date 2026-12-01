from dataclasses import replace
import unittest
from markers import MOD,make,Mapping,infer_zero_and_polarity,audit,signed_nearest


class MarkTest(unittest.TestCase):
    def setUp(self):
        self.s=make()
        self.m=infer_zero_and_polarity(self.s[0],self.s[1],self.s[5])

    def test_independent_manual_examples_and_return(self):
        self.assertEqual(self.m,Mapping(123,-1))
        self.assertEqual((self.s[1].raw_count,self.s[5].raw_count),(4019,303))
        r=audit(self.s,self.m)
        self.assertEqual(r["position_misses"],[])
        self.assertEqual(r["direction_misses"],[])
        self.assertEqual(r["endpoint_raw_residue_ticks"],0)

    def test_terminal_closure_does_not_prove_correct_polarity(self):
        r=audit(self.s,Mapping(123,1))
        self.assertEqual(r["endpoint_raw_residue_ticks"],0)
        self.assertEqual(len(r["direction_misses"]),8)

    def test_terminal_closure_does_not_prove_correct_zero(self):
        r=audit(self.s,Mapping(127,-1))
        self.assertEqual(r["endpoint_raw_residue_ticks"],0)
        self.assertEqual(r["direction_misses"],[])
        self.assertEqual(r["position_misses"][0],(0,4))

    def test_holdout_and_revisit_separate_from_calibration(self):
        s=list(self.s)
        s[3]=replace(s[3],raw_count=(s[3].raw_count+3)%MOD)
        r=audit(s,self.m)
        self.assertEqual(r["position_misses"],[(3,-3)])
        self.assertEqual(r["marked_spreads_ticks"]["plus_200"],3)
        self.assertEqual(r["endpoint_raw_residue_ticks"],0)

    def test_incomplete_anchors_and_half_turn_refused(self):
        with self.assertRaises(ValueError):
            infer_zero_and_polarity(self.s[0],self.s[1],self.s[1])
        with self.assertRaises(ValueError):
            signed_nearest(MOD//2)
        with self.assertRaises(ValueError):
            audit(self.s,self.m,max_step=200)

    def test_identity_and_ordinal_gaps_refused(self):
        s=list(self.s)
        s[3]=replace(s[3],session="other")
        with self.assertRaises(ValueError):
            audit(s,self.m)
        with self.assertRaises(ValueError):
            audit(self.s[:2]+self.s[3:],self.m)
