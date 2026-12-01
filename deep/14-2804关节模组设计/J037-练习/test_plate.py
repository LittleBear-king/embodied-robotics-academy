from dataclasses import replace
from fractions import Fraction as Q
import unittest
from plate import LAYOUT,POSE,TAG,add,rotate,locate,make,audit,guarded_circle


class PlateTest(unittest.TestCase):
    def test_independently_derived_local_axes(self):
        k,r=audit(make())
        self.assertEqual(k,1)
        self.assertEqual(r["A"]["residual_mm"],(Q(".03"),0))
        self.assertEqual(r["B"]["residual_mm"],(Q(".18"),0))
        self.assertEqual(r["C"]["residual_mm"],(Q(".28"),0))
        self.assertEqual(r["D"]["residual_mm"],(0,Q(".04")))

    def test_registration_and_ligament_are_separate(self):
        _,r=audit(make())
        self.assertEqual([r[i]["registration_guard"][2] for i in "ABCD"],
                         ["positive_witness","unresolved","negative_witness","positive_witness"])
        self.assertEqual(r["D"]["ligament_guard"][2],"negative_witness")
        self.assertAlmostEqual(r["D"]["ligament_guard"][1],-.11)

    def test_hole_order_is_not_identity(self):
        self.assertEqual(audit(make()[::-1]),audit(make()))
        with self.assertRaises(ValueError):
            audit(make()[:-1]+(make()[0],))

    def test_translation_rotation_with_datum(self):
        def change(v):
            return add(rotate(v,1),(3,-9))
        a,a_rows=audit(make())
        b,b_rows=audit(tuple(replace(h,center=change(h.center)) for h in make()),
                      pilot=change(POSE),key=change(TAG))
        self.assertEqual(b,(a+1)%4)
        self.assertEqual(a_rows,b_rows)

    def test_no_ligament_evidence_and_mixed_frame(self):
        altered=tuple(replace(h,represented_edge_center_dist_mm=None) if h.identity=="D" else h for h in make())
        self.assertIsNone(audit(altered)[1]["D"]["ligament_guard"])
        with self.assertRaises(ValueError):
            audit(tuple(replace(h,reference="other") for h in make()))

    def test_guard_is_strict_at_exact_edge(self):
        e=Q(".03")
        self.assertEqual(guarded_circle(Q(".2"),Q(".17")**2,e)[2],"unresolved")
        self.assertEqual(guarded_circle(Q(".2"),Q(".23")**2,e)[2],"unresolved")
        self.assertEqual(guarded_circle(Q(".2"),Q(".231")**2,e)[2],"negative_witness")

    def test_missing_key_is_not_guessed_from_holes(self):
        with self.assertRaises(ValueError):
            locate(POSE,POSE)
        with self.assertRaises(ValueError):
            audit(make(),key=(105,51))
