"""Synthetic field-feedback ledger: never reads or contacts actual stakeholders."""
from dataclasses import dataclass, replace
import unittest


STREAMS = ("finding", "field-unknowns", "supplier-review", "evidence-archive")


@dataclass(frozen=True)
class Card:
    case: str
    stream: str
    status: str  # paper-verified, open, planned


def review(case, cards):
    summary = {}
    for stream in STREAMS:
        rows = [c for c in cards if c.case == case and c.stream == stream]
        if len(rows) == 0:
            summary[stream] = "missing"
        elif len(rows) != 1:
            summary[stream] = "ambiguous"
        elif rows[0].status != "paper-verified":
            summary[stream] = "still-open"
        else:
            summary[stream] = "paper-accounted"
    status = ("paper-review-complete" if set(summary.values()) == {"paper-accounted"}
              else "paper-review-incomplete")
    return status, summary


CARDSET = [Card("fictional-return", k, "paper-verified") for k in STREAMS]


class Tests(unittest.TestCase):
    def test_complete_is_review_only(self):
        self.assertEqual(review("fictional-return", CARDSET),
                         ("paper-review-complete", dict.fromkeys(STREAMS, "paper-accounted")))

    def test_supplier_plan_and_archive_do_not_close_unknown(self):
        rows = [CARDSET[0], replace(CARDSET[1], status="open"),
                replace(CARDSET[2], status="planned"), CARDSET[3]]
        self.assertEqual(review("fictional-return", rows),
                         ("paper-review-incomplete", {"finding": "paper-accounted",
                          "field-unknowns": "still-open", "supplier-review": "still-open",
                          "evidence-archive": "paper-accounted"}))

    def test_foreign_case_does_not_fill_missing_slot(self):
        rows = CARDSET[:3]+[replace(CARDSET[3], case="other")]
        self.assertEqual(review("fictional-return", rows)[1]["evidence-archive"], "missing")

    def test_two_different_claims_ambiguous(self):
        rows = CARDSET+[replace(CARDSET[0], status="open")]
        self.assertEqual(review("fictional-return", rows)[1]["finding"], "ambiguous")

    def test_each_stream_independent(self):
        for row in CARDSET:
            got = review("fictional-return", [c for c in CARDSET if c != row])
            self.assertEqual(got[0], "paper-review-incomplete")
            self.assertEqual(got[1][row.stream], "missing")


if __name__ == "__main__":
    unittest.main(verbosity=2)
