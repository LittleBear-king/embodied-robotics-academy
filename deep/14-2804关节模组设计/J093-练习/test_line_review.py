import json
import unittest
from fixtures import OBS
from line_review import assess


class LineReviewTest(unittest.TestCase):
    def data(self):
        return json.loads(OBS)

    def test_neutral_midpoint_independent_of_absolute_count(self):
        d=self.data()
        x,y=(assess(d[k]) for k in ("nominal","reinstalled"))
        self.assertTrue(x["paper_suite_matches"])
        self.assertTrue(y["paper_suite_matches"])
        self.assertEqual((x["positive_span_tick"],x["negative_span_tick"]), (100,-100))
        self.assertEqual((y["positive_span_tick"],y["negative_span_tick"]), (101,-102))
        self.assertEqual(y["twice_midpoint_offset_tick"],-1)
        self.assertFalse(y["line_release"])

    def test_reversed_direction_and_same_apparent_zero(self):
        x=assess(self.data()["opposed"])
        self.assertEqual(x["zero"],"paper_zero_stable")
        self.assertEqual(x["direction"],"paper_direction_or_span_mismatch")
        self.assertFalse(x["paper_suite_matches"])

    def test_drift_does_not_fix_direction(self):
        x=assess(self.data()["creep"])
        self.assertEqual(x["neutral_drift_tick"],5)
        self.assertEqual(x["direction"],"paper_direction_matches")
        self.assertEqual(x["zero"],"paper_zero_mismatch")

    def test_structure_and_identity_are_independent(self):
        d=self.data()
        self.assertFalse(assess(d["wrong_datum"])["identity_matched"])
        x=assess(d["inconsistent_structure"])
        self.assertEqual(x["zero"],"paper_zero_stable")
        self.assertEqual(x["direction"],"paper_direction_matches")
        self.assertFalse(x["paper_suite_matches"])
        self.assertFalse(x["physical_fixture_qualified"])

    def test_absent_wrong_types_and_unknown_structure(self):
        p=self.data()["nominal"]
        p["minus_tick"]=None
        self.assertEqual(assess(p)["direction"],"missing_ticks")
        p["minus_tick"]=True
        with self.assertRaises(ValueError):
            assess(p)
        p=self.data()["nominal"]
        p["structure_record"]="approved"
        with self.assertRaises(ValueError):
            assess(p)

    def test_independent_midpoint_detects_offset(self):
        p=self.data()["nominal"]
        p.update(plus_tick=1104,minus_tick=905)
        x=assess(p)
        self.assertEqual(x["direction"],"paper_direction_matches")
        self.assertEqual(x["twice_midpoint_offset_tick"],9)
        self.assertEqual(x["zero"],"paper_zero_mismatch")
