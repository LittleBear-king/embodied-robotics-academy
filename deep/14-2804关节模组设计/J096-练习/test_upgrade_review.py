import json
import unittest
from fixtures import CHANGES
from upgrade_review import review


class UpgradeReviewTest(unittest.TestCase):
    def data(self):
        return json.loads(CHANGES)

    def test_board_has_own_and_common_checks(self):
        z=review(self.data()["board"])
        self.assertEqual(set(z["required"]),{"identity","unchanged_guard_paper","interface_semantics","power_paper","command_direction"})
        self.assertTrue(z["paper_complete"])
        self.assertFalse(z["physical_upgrade"])
        self.assertFalse(z["permission_to_use"])

    def test_transmission_missing_thermal(self):
        z=review(self.data()["transmission_incomplete"])
        self.assertEqual(z["required"]["thermal_scope"],"missing")
        self.assertFalse(z["paper_complete"])

    def test_old_sensor_evidence_wrong_revision(self):
        z=review(self.data()["sensor_stale"])
        self.assertEqual(z["required"]["zero_ref"],"wrong_revision")
        self.assertEqual(z["required"]["observed_timing"],"replayed")

    def test_union_and_no_extra_substitution(self):
        p=self.data()["multi"]
        self.assertEqual(len(review(p)["required"]),9)
        rec=p["evidence"].pop("datum_trace")
        p["evidence"]["geometry_chain"]=rec
        z=review(p)
        self.assertEqual(z["required"]["datum_trace"],"missing")
        self.assertEqual(z["ignored_extras"],["geometry_chain"])

    def test_bad_classes_and_version_pair(self):
        for changed in ([],["sensor","sensor"],["battery"]):
            p=self.data()["board"]
            p["changed"]=changed
            with self.assertRaises(ValueError):
                review(p)
        p=self.data()["board"]
        p["after"]="production"
        with self.assertRaises(ValueError):
            review(p)

    def test_failed_common_cannot_approve(self):
        p=self.data()["board"]
        p["evidence"]["unchanged_guard_paper"]["state"]="failed"
        self.assertFalse(review(p)["paper_complete"])
