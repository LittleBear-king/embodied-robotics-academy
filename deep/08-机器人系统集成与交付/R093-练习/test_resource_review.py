import unittest
import json
from decimal import Decimal
from fixtures import DOC
from resource_review import budget


class ResourceTest(unittest.TestCase):
    def data(self):
        return json.loads(DOC)

    def test_independent_cpu_units_and_bound(self):
        x=budget(self.data())
        self.assertEqual(x["cpu_per_task_us_per_s"]["control"],(320000,360000))
        self.assertEqual(Decimal(x["cpu_nominal"]),Decimal(".68"))
        self.assertEqual(Decimal(x["cpu_upper"]),Decimal(".76"))
        self.assertTrue(x["cpu_budget_matches"])

    def test_payload_true_wire_false(self):
        x=budget(self.data())
        self.assertEqual((x["payload_bps"],x["wire_nominal_bps"],x["wire_upper_bps"]),
                         (184000,260800,265024))
        self.assertFalse(x["wire_budget_matches"])
        self.assertFalse(x["end_to_end_deadline_proved"])

    def test_exact_boundary_and_no_hardware_claim(self):
        d=self.data()
        d["requirements"]["wire_bps"]=265024
        d["requirements"]["cpu_fraction"]=.76
        x=budget(d)
        self.assertTrue(x["wire_budget_matches"])
        self.assertTrue(x["cpu_budget_matches"])
        self.assertFalse(x["real_measurement"])

    def test_wrong_layer_and_duplicates(self):
        d=self.data()
        d["flows"][0]["layer"]="application"
        with self.assertRaisesRegex(ValueError,"layer"):
            budget(d)
        d=self.data()
        d["tasks"].append(d["tasks"][0])
        with self.assertRaisesRegex(ValueError,"duplicate"):
            budget(d)

    def test_negative_or_wrong_units(self):
        d=self.data()
        d["tasks"][0]["plus_us"]=-1
        with self.assertRaises(ValueError):
            budget(d)
        d=self.data()
        d["flows"][0]["payload_b"]=True
        with self.assertRaises(ValueError):
            budget(d)

    def test_no_extra_frames_is_still_wire_not_payload(self):
        d=self.data()
        for f in d["flows"]:
            f["plus_frames_in_1s"]=0
        x=budget(d)
        self.assertEqual(x["wire_upper_bps"],x["wire_nominal_bps"])
        self.assertGreater(x["wire_nominal_bps"],x["payload_bps"])
