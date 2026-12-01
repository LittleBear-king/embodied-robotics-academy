"""Eight paper labels, no tool movements or real assembly."""
from dataclasses import dataclass, replace
import unittest


@dataclass(frozen=True)
class Card:
    label: str
    datum: str
    observe: str = ""
    hide: str = ""


PAPER = (
    Card("scope", "A"),
    Card("reference", "A"),
    Card("outer-check", "A", "outer"),
    Card("transfer", "A"),
    Card("inner-check", "A", "inner"),
    Card("close-drawing", "A", hide="inner"),
    Card("final-check", "A", "outer"),
    Card("archive", "A"),
)
EDGES = (("scope", "reference"), ("reference", "outer-check"),
         ("reference", "transfer"), ("transfer", "inner-check"),
         ("inner-check", "close-drawing"), ("close-drawing", "final-check"),
         ("final-check", "archive"))


def audit(cards):
    labels = [c.label for c in cards]
    if len(labels) != len(PAPER) or set(labels) != {p.label for p in PAPER}:
        raise ValueError("requires the eight distinct paper cards")
    pos = {name: i for i, name in enumerate(labels)}
    order = [(a, b) for a, b in EDGES if pos[a] >= pos[b]]
    hidden, blind, mismatch = set(), [], []
    for card in cards:
        if card.datum != "A":
            mismatch.append(card.label)
        if card.observe and card.observe in hidden:
            blind.append(card.label)
        if card.hide:
            hidden.add(card.hide)
    return order, blind, mismatch


class Tests(unittest.TestCase):
    def test_valid_story(self):
        self.assertEqual(audit(PAPER), ([], [], []))

    def test_early_close_causes_two_distinct_failures(self):
        changed = (*PAPER[:4], PAPER[5], PAPER[4], *PAPER[6:])
        self.assertEqual(audit(changed), ([("inner-check", "close-drawing")], ["inner-check"], []))

    def test_wrong_reference_not_order_failure(self):
        changed = (*PAPER[:4], replace(PAPER[4], datum="B"), *PAPER[5:])
        self.assertEqual(audit(changed), ([], [], ["inner-check"]))

    def test_paper_occlusion_with_right_order(self):
        changed = (*PAPER[:3], replace(PAPER[3], hide="inner"), *PAPER[4:])
        self.assertEqual(audit(changed), ([], ["inner-check"], []))

    def test_missing_card_rejected(self):
        with self.assertRaises(ValueError):
            audit(PAPER[:-1])


if __name__ == "__main__":
    unittest.main(verbosity=2)
