import json
import unittest
from fixtures import CONTEXTS
from integration_review import review


class IntegrationTest(unittest.TestCase):
    def data(self):
        return json.loads(CONTEXTS)

    def test_only_paper_duck_matches(self):
        r=review(self.data())
        self.assertEqual(r["duck"]["state"],"paper_envelope_matches")
        self.assertEqual(r["duck"]["metrics"]["duty"],.5)
        self.assertTrue(all(not x["physical_swap_approved"] for x in r.values()))

    def test_axis_caps_alone_miss_joint_power(self):
        x=review(self.data())["quadruped"]
        self.assertLess(x["metrics"]["torque_abs"],2)
        self.assertLess(x["metrics"]["speed_abs"],4)
        self.assertAlmostEqual(x["metrics"]["positive_work_rate"],5.94,12)
        self.assertEqual(x["violations"],["positive_work_rate"])

    def test_longer_small_effort_can_differ(self):
        x=review(self.data())["arm"]
        self.assertEqual(x["violations"],["duty"])
        self.assertEqual(x["metrics"]["duty"],.75)

    def test_signed_negative_power_and_static_effort(self):
        d=self.data()
        d["cases"]["duck"]["segments"][0]["speed"]=-2
        d["cases"]["duck"]["segments"][1]["tau"]=.5
        r=review(d)["duck"]
        self.assertEqual(r["violations"],["duty","negative_work_rate"])
        self.assertEqual(r["metrics"]["positive_work_rate"],0)

    def test_context_and_missing_value_refused(self):
        r=review(self.data())
        self.assertEqual(r["arm_other_datum"]["state"],"paper_context_mismatch")
        self.assertEqual(r["unknown_speed"]["state"],"paper_missing_exposure")

    def test_unusable_input(self):
        d=self.data()
        d["cases"]["duck"]["segments"][0]["t"]=0
        with self.assertRaises(ValueError):
            review(d)
        d=self.data()
        d["scope"]="real_integration"
        with self.assertRaises(ValueError):
            review(d)
