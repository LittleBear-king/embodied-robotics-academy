import json
import unittest
from select_focus import ROOT, select

class FocusTest(unittest.TestCase):
    rows = json.loads((ROOT / "focus.json").read_text(encoding="utf-8"))

    def test_single_selection(self):
        got = select(self.rows, 8)
        self.assertEqual(got["selected"], "system")
        self.assertEqual(got["held"], {"mechanical": "prerequisites", "perception": "budget"})
        self.assertFalse(got["qualification"])

    def test_tie_does_not_choose(self):
        self.assertEqual(select(self.rows, 9)["tied"], ["perception", "system"])
        self.assertIsNone(select(self.rows, 9)["selected"])

    def test_removing_only_blocker(self):
        a, b, c = self.rows
        self.assertEqual(select([dict(a, prerequisites=True), b, c], 8)["selected"], "mechanical")

    def test_empty_budget_preserves_unknown(self):
        self.assertIsNone(select(self.rows, 0)["selected"])

    def test_covered_not_plan(self):
        self.assertEqual(select([dict(self.rows[-1], coverage=3)], 8)["held"], {"system": "no_gap"})

    def test_duplicate_and_invalid_units(self):
        with self.assertRaises(ValueError):
            select([self.rows[-1], self.rows[-1]], 9)
        with self.assertRaises(ValueError):
            select([dict(self.rows[-1], hours=False)], 9)
