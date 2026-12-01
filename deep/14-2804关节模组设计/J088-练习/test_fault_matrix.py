from fixtures import CSV
from fault_matrix import parse
import unittest


class FaultMatrixTest(unittest.TestCase):
    def setUp(self):
        self.r=parse(CSV)

    def test_orthogonal_cases_and_quiet(self):
        self.assertEqual(self.r["quiet"]["labels"],[])
        self.assertEqual(self.r["mech_only"]["labels"],["vibration_excess"])
        self.assertEqual(self.r["power_first"]["labels"],["rail_drop_precedes_reset"])
        self.assertEqual(self.r["comm_only"]["labels"],["communication_anomaly"])

    def test_overlap_never_declares_single_cause(self):
        r=self.r["mixed"]
        self.assertEqual(r["verdict"],"multiple_signatures")
        self.assertEqual(len(r["labels"]),3)
        self.assertFalse(r["root_cause_proved"])
        self.assertTrue(all(not x["real_test"] for x in self.r.values()))

    def test_delay_requires_clock_and_supported_order(self):
        for k in ("one_clock_missing","reset_precedes_voltage"):
            x=self.r[k]
            self.assertIn("rail_reset_order_unproved",x["unresolved"])
            self.assertNotIn("rail_drop_precedes_reset",x["labels"])

    def test_missing_reference_is_not_quiet(self):
        self.assertIn("mechanical_channel_missing",self.r["missing_mech"]["unresolved"])

    def test_inadequate_time_resolution_and_missing_rail(self):
        x=parse(CSV.replace("9,4,8,0.1,0.1,0,true","9,4,6,0.1,0.1,0,true"))
        self.assertIn("rail_reset_order_unproved",x["power_first"]["unresolved"])
        x=parse(CSV.replace("quiet,12","quiet,"))
        self.assertIn("rail_not_measured",x["quiet"]["unresolved"])

    def test_refuses_data_type_and_duplicate(self):
        for data in (CSV+CSV.splitlines()[1]+"\n", CSV.replace(",9,true",",8.4,true"),
                     CSV.replace("quiet,12","quiet,nan")):
            with self.assertRaises(ValueError):
                parse(data)
