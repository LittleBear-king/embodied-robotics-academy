import json
import unittest
from fixtures import DATA
from lineage_review import trace


class LineageTest(unittest.TestCase):
    def data(self):
        return json.loads(DATA)

    def test_exact_effective_boundary(self):
        o=trace(self.data())["events"]
        self.assertEqual(o["e-before"]["lineage"]["board"],"B-A1")
        self.assertEqual(o["e-cut"]["lineage"]["board"],"B-A2")
        self.assertEqual(o["e-before"]["lineage"]["firmware"],"F-1")
        self.assertEqual(o["e-cut"]["lineage"]["firmware"],"F-2")
        self.assertEqual(o["e-before"]["lineage"]["winding"],o["e-cut"]["lineage"]["winding"])

    def test_unknowns_remain_distinct(self):
        o=trace(self.data())["events"]
        self.assertEqual(o["e-end"]["state"],"no_applicable_version")
        self.assertEqual(o["e-gap"]["state"],"no_applicable_version")
        self.assertEqual(o["e-no-time"]["state"],"time_missing")
        self.assertEqual(o["e-unknown"]["state"],"unknown_module")
        self.assertEqual(o["e-missing"]["state"],"incomplete_lineage")
        self.assertIsNone(o["e-missing"]["lineage"]["winding"])

    def test_not_a_field_fault_or_real_write(self):
        r=trace(self.data())
        self.assertFalse(r["real_fault_identified"])
        self.assertFalse(r["field_records_written"])

    def test_overlapping_changes_refused(self):
        d=self.data()
        d["versions"]["paper-A"][1]["from"]=9
        with self.assertRaisesRegex(ValueError,"overlapping"):
            trace(d)

    def test_bad_dates_and_duplicate_events(self):
        d=self.data()
        d["events"][0]["t"]=True
        with self.assertRaises(ValueError):
            trace(d)
        d=self.data()
        d["events"].append(d["events"][0])
        with self.assertRaisesRegex(ValueError,"duplicate"):
            trace(d)

    def test_non_paper_scope_refused(self):
        d=self.data()
        d["scope"]="real_line"
        with self.assertRaisesRegex(ValueError,"paper"):
            trace(d)
