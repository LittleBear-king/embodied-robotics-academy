"""Paper connector audit. Abstract tokens only; no equipment or pin data."""
import sys
import unittest
from collections import Counter
from dataclasses import dataclass, replace


@dataclass(frozen=True)
class Card:
    expected: str = "virtual-A"
    found: str | None = "virtual-A"
    orientation: str | None = "mark-up"
    route: str | None = "channel-east"
    checked: bool | None = True
    checked_identity: str | None = "virtual-A"


def review(card):
    evidence = (
        ("identity", card.found, card.expected),
        ("orientation", card.orientation, "mark-up"),
        ("route", card.route, "channel-east"),
        ("inspection", card.checked, True),
        ("inspection_identity", card.checked_identity, card.expected),
    )
    reject = []
    unknown = []
    for field, got, wanted in evidence:
        if got is None:
            unknown.append(field + ":missing")
        elif got != wanted:
            reject.append(field + ":conflict")
    return "hold" if reject else "pending" if unknown else "candidate", tuple(reject + unknown)


def fixtures():
    base = Card()
    yield "nominal", base
    yield "same_shape_wrong_end", replace(base, found="virtual-B")
    yield "inverted", replace(base, orientation="mark-down")
    yield "route_conflict", replace(base, route="channel-west")
    yield "inspection_conflict", replace(base, checked=False)
    yield "copy_from_other_card", replace(base, checked_identity="virtual-B")
    yield "label_missing", replace(base, found=None)
    yield "route_unknown", replace(base, route=None)
    yield "checked_without_identity", replace(base, checked_identity=None)
    yield "multiple", replace(base, found="virtual-B", route=None, checked=False)


class Tests(unittest.TestCase):
    def test_independent_axes(self):
        for k,v in (("found","virtual-B"),("orientation","mark-down"),
                    ("route","channel-west"),("checked",False),
                    ("checked_identity","virtual-B")):
            self.assertEqual(review(replace(Card(),**{k:v}))[0],"hold")

    def test_wrong_identity_vs_not_confirmed(self):
        self.assertEqual(review(Card(found="virtual-B")),
                         ("hold",("identity:conflict",)))
        self.assertEqual(review(Card(found=None)),
                         ("pending",("identity:missing",)))

    def test_missing_card_identity(self):
        self.assertEqual(review(Card(checked_identity=None)),
                         ("pending",("inspection_identity:missing",)))

    def test_multiple_not_masked(self):
        self.assertEqual(review(Card(found="virtual-B", route=None, checked=False)),
                         ("hold",("identity:conflict","inspection:conflict","route:missing")))

    def test_denominator(self):
        self.assertEqual(Counter(review(r)[0] for _,r in fixtures()),
                         {"candidate":1,"pending":3,"hold":6})


if __name__ == "__main__":
    if sys.argv[1:]==["--test"]:
        unittest.main(argv=[sys.argv[0]],verbosity=2)
    elif not sys.argv[1:]:
        for name,r in fixtures():
            print(name,*review(r))
    else:
        raise SystemExit("usage: harness_card.py [--test]")
