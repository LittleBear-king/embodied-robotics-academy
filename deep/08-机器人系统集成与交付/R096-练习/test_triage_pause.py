import json
import unittest
from triage_pause import ROOT, triage

class PauseTest(unittest.TestCase):
    data = json.loads((ROOT / "pause.json").read_text(encoding="utf-8"))

    def test_backlog_only(self):
        self.assertEqual(triage(self.data["D3"]), "backlog_signature_only")

    def test_stale_only(self):
        self.assertEqual(triage(self.data["E2"]), "stale_signature_only")

    def test_combination_and_neither(self):
        self.assertEqual(triage(self.data["G8"]), "compatible_with_both")
        self.assertEqual(triage(self.data["H1"]), "no_signature")

    def test_missing(self):
        self.assertEqual(triage(self.data["L5"]), "insufficient")

    def test_boundary_and_impossible(self):
        row = dict(self.data["D3"], cpu_ms=25)
        self.assertEqual(triage(row), "backlog_signature_only")
        self.assertEqual(triage(dict(row, cpu_ms=26)), "no_signature")
        self.assertEqual(triage(dict(row, cpu_ms=101)), "invalid_interval")

    def test_invalid_numeric_and_nonpause(self):
        row = self.data["D3"]
        self.assertEqual(triage(dict(row, queue_after=True)), "invalid_numeric")
        self.assertEqual(triage(dict(row, paused=False)), "not_a_pause")
