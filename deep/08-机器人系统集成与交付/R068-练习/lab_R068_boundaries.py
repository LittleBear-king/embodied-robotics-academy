"""Pure fictional records; cannot operate a device or certify a safety function."""
from dataclasses import dataclass, replace
import unittest


@dataclass(frozen=True)
class Record:
    kind: str
    round_id: str
    source: str


EXPECTED = {
    "request": "paper-interface",
    "receipt": "paper-desk",
    "handover-note": "paper-reviewer",
    "separate-observation": "paper-observer",
}


def report(records, round_id):
    out = {kind: "unseen" for kind in EXPECTED}
    for item in records:
        if item.kind not in EXPECTED:
            raise ValueError("unknown fictional fact")
        if item.round_id != round_id or item.source != EXPECTED[item.kind]:
            continue
        out[item.kind] = "seen-in-paper"
    return out


class Tests(unittest.TestCase):
    request = Record("request", "A", "paper-interface")
    receipt = Record("receipt", "A", "paper-desk")
    handover = Record("handover-note", "A", "paper-reviewer")
    observed = Record("separate-observation", "A", "paper-observer")

    def test_request_and_receipt_not_independent_observation(self):
        out = report([self.request, self.receipt], "A")
        self.assertEqual(out["request"], "seen-in-paper")
        self.assertEqual(out["receipt"], "seen-in-paper")
        self.assertEqual(out["separate-observation"], "unseen")

    def test_wrong_source_cannot_relabel_request(self):
        mislabel = replace(self.request, kind="separate-observation")
        self.assertEqual(report([mislabel], "A")["separate-observation"], "unseen")

    def test_previous_round_not_current_handover(self):
        out = report([replace(self.handover, round_id="B"), self.observed], "A")
        self.assertEqual(out["handover-note"], "unseen")
        self.assertEqual(out["separate-observation"], "seen-in-paper")

    def test_all_four_still_no_certificate(self):
        out = report([self.request, self.receipt, self.handover, self.observed], "A")
        self.assertEqual(set(out), set(EXPECTED))
        self.assertEqual(set(out.values()), {"seen-in-paper"})

    def test_unknown_label(self):
        with self.assertRaises(ValueError):
            report([Record("unsafe-claim", "A", "paper-desk")], "A")


if __name__ == "__main__":
    unittest.main(verbosity=2)
