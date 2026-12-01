"""All examples are fictional; no market, authorities, or real standards modeled."""
from dataclasses import dataclass, replace
import unittest


CATEGORIES = ("criterion", "report", "label", "responsibility")


@dataclass(frozen=True)
class Scope:
    region: str
    use: str
    revision: str


@dataclass(frozen=True)
class Card:
    scope: Scope
    category: str
    status: str


def review(target, cards):
    results = {}
    for category in CATEGORIES:
        items = [c for c in cards if c.scope == target and c.category == category]
        if len(items) == 0:
            results[category] = "missing"
        elif len(items) != 1:
            results[category] = "ambiguous"
        elif items[0].status != "fictional-attestation":
            results[category] = "unsupported"
        else:
            results[category] = "paper-attested"
    return results


A = Scope("toy-market-a", "display", "r1")
PACK = [Card(A, cat, "fictional-attestation") for cat in CATEGORIES]


class Tests(unittest.TestCase):
    def test_criterion_and_label_do_not_supply_report_or_owner(self):
        self.assertEqual(review(A, [PACK[0], PACK[2]]),
                         {"criterion": "paper-attested", "report": "missing",
                          "label": "paper-attested", "responsibility": "missing"})

    def test_use_market_and_revision_are_all_independent(self):
        for updates in ({"region": "toy-market-b"}, {"use": "work"}, {"revision": "r2"}):
            self.assertEqual(set(review(replace(A, **updates), PACK).values()), {"missing"})

    def test_planned_document_not_observation(self):
        self.assertEqual(review(A, [replace(PACK[1], status="planned")])["report"], "unsupported")

    def test_duplicate_not_silently_chosen(self):
        self.assertEqual(review(A, [*PACK, replace(PACK[1], status="conflict")])["report"],
                         "ambiguous")

    def test_all_labels_no_market_release(self):
        self.assertEqual(review(A, PACK), dict.fromkeys(CATEGORIES, "paper-attested"))
        self.assertNotIn("release", review(A, PACK))


if __name__ == "__main__":
    unittest.main(verbosity=2)
