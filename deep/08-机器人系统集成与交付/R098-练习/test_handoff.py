import json
import unittest
from handoff import ROOT, COMMON, render

class HandoffTest(unittest.TestCase):
    record = json.loads((ROOT / "record.json").read_text(encoding="utf-8"))

    def test_factual_parity(self):
        lead, op = (render(self.record, name) for name in ("lead", "operator"))
        self.assertEqual(lead["common"], op["common"])
        self.assertEqual(set(lead["common"]), set(COMMON))

    def test_different_detail(self):
        self.assertEqual(set(render(self.record, "lead")["details"]), {"decision_needed"})
        self.assertEqual(set(render(self.record, "operator")["details"]), {"entry", "expected", "negative"})

    def test_neither_action_nor_approval(self):
        for role in ("lead", "operator"):
            row = render(self.record, role)
            self.assertFalse(row["sent"])
            self.assertFalse(row["approved"])

    def test_empty_risk_rejected(self):
        with self.assertRaises(ValueError):
            render(dict(self.record, blocked_by=" "), "lead")

    def test_scope_refusal(self):
        with self.assertRaises(ValueError):
            render(dict(self.record, scope="deployment"), "operator")

    def test_wrong_audience_rejected(self):
        with self.assertRaises(ValueError):
            render(self.record, "public")
