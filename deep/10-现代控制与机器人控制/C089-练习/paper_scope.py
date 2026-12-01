"""Static paper-map evidence auditor. No motion, devices, or release decisions."""
from dataclasses import dataclass, replace
import sys
import unittest

Cell = tuple[int, int]
Interval = tuple[int, int]


@dataclass(frozen=True)
class Sheet:
    revision: str
    valid_ticks: Interval
    seen: frozenset[Cell]
    occluded: frozenset[Cell]
    marks: frozenset[Cell]


@dataclass(frozen=True)
class Result:
    outside: tuple[Cell, ...]
    hidden: tuple[Cell, ...]
    conflicting_marks: tuple[Cell, ...]
    missing_ticks: tuple[int, ...]
    variant_mismatch: bool
    scope: str = "PAPER_ONLY_NO_RELEASE"


def audit(envelope, review_ticks, required_revision, sheet):
    a, b = review_ticks
    c, d = sheet.valid_ticks
    if a > b or c > d or not envelope:
        raise ValueError("empty or inverted review scope")
    hidden = envelope & sheet.occluded
    uncharted = envelope - sheet.seen - sheet.occluded
    return Result(
        tuple(sorted(uncharted)),
        tuple(sorted(hidden)),
        tuple(sorted(envelope & sheet.marks)),
        tuple(t for t in range(a, b+1) if not c <= t <= d),
        required_revision != sheet.revision,
    )


ENVELOPE = frozenset({(1, 1), (2, 1), (2, 2)})
BASE = Sheet("paper-A", (2, 5), ENVELOPE, frozenset(), frozenset())


class Tests(unittest.TestCase):
    def test_no_marks_is_not_authorization(self):
        result = audit(ENVELOPE, (2, 5), "paper-A", BASE)
        self.assertEqual(result, Result((), (), (), (), False))
        self.assertEqual(result.scope, "PAPER_ONLY_NO_RELEASE")

    def test_occlusion_precedes_seen_in_ambiguity(self):
        result = audit(ENVELOPE, (2, 5), "paper-A",
                       replace(BASE, occluded=frozenset({(2, 2)})))
        self.assertEqual(result.hidden, ((2, 2),))
        self.assertEqual(result.outside, ())

    def test_missing_coverage_and_marks_are_separate(self):
        result = audit(ENVELOPE, (2, 5), "paper-A",
                       replace(BASE, seen=frozenset({(1, 1)}),
                               marks=frozenset({(1, 1), (9, 9)})))
        self.assertEqual(result.outside, ((2, 1), (2, 2)))
        self.assertEqual(result.conflicting_marks, ((1, 1),))

    def test_stale_and_revision_mismatch_are_not_collapsed(self):
        result = audit(ENVELOPE, (1, 6), "paper-B", BASE)
        self.assertEqual(result.missing_ticks, (1, 6))
        self.assertTrue(result.variant_mismatch)
        self.assertEqual(result.scope, "PAPER_ONLY_NO_RELEASE")

    def test_envelope_expansion_and_bad_interval(self):
        result = audit(ENVELOPE | {(3, 1)}, (5, 5), "paper-A", BASE)
        self.assertEqual(result.outside, ((3, 1),))
        self.assertEqual(result.missing_ticks, ())
        with self.assertRaises(ValueError):
            audit(ENVELOPE, (5, 4), "paper-A", BASE)


if __name__ == "__main__":
    if "--demo" in sys.argv:
        print(audit(ENVELOPE, (2, 5), "paper-A", BASE))
        print(audit(ENVELOPE | {(3, 1)}, (1, 6), "paper-B",
                    replace(BASE, occluded=frozenset({(2, 2)}),
                            marks=frozenset({(1, 1)}))))
    else:
        unittest.main()
