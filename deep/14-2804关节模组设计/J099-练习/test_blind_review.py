import json
import math
import unittest
from fixtures import CSV, OBSERVATION
from blind_review import check


class PeerReviewTest(unittest.TestCase):
    def data(self):
        return json.loads(OBSERVATION)

    def test_two_independent_witness_points_and_volume(self):
        r=check(CSV,self.data())
        self.assertEqual(r["axis_oriented_by_witness"],(0,.6,.8))
        self.assertAlmostEqual(r["expected_volume_mm3"],18*math.pi,12)
        self.assertTrue(r["paper_witness_matches"])
        self.assertFalse(r["actual_joint_or_fit_qualified"])

    def test_unoriented_cylindrical_surface_vs_witness(self):
        d=self.data()
        d["axis_unit"]=[0,-.6,-.8]
        self.assertEqual(check(CSV,d)["axis_oriented_by_witness"],(0,.6,.8))

    def test_anchor_shift_along_axis_or_off_axis(self):
        d=self.data()
        d["axis_point_mm"]=[2,6,8]
        self.assertTrue(check(CSV,d)["checks"]["line_shape"])
        d["axis_point_mm"]=[3,6,8]
        self.assertFalse(check(CSV,d)["checks"]["line_shape"])

    def test_wrong_unit_and_wrong_shape(self):
        d=self.data()
        d["axis_unit"]=[0,6,8]
        d["radius_mm"]=.0015
        r=check(CSV,d)
        self.assertFalse(r["checks"]["line_shape"])
        self.assertFalse(r["checks"]["radius"])

    def test_no_witness_or_coincident_points(self):
        for c in ("",CSV.replace("2,9,12","2,3,4")):
            with self.assertRaises(ValueError):
                check(c,self.data())

    def test_volume_failure_cannot_be_masked_by_axis(self):
        d=self.data()
        d["volume_mm3"]+=1
        r=check(CSV,d)
        self.assertTrue(r["checks"]["line_shape"])
        self.assertFalse(r["checks"]["volume"])
        self.assertFalse(r["paper_witness_matches"])
