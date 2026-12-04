from dataclasses import replace
from itertools import permutations, product
import unittest

from handover import Observation, CHANNELS, evaluate

ITEM, PARCEL = "duck-a1", "crate-c7"
TARGET = {"package": PARCEL, "appearance": ITEM, "function": ITEM}
A = Observation("a", "dispatch", "package", PARCEL, "paper-box", False)
B = Observation("b", "receive", "package", PARCEL, "paper-box", True)
C = Observation("c", "receive", "function", ITEM, "paper-behavior", True)
D = Observation("d", "dispatch", "function", ITEM, "paper-display", False)
METHODS = {"package": "paper-box", "appearance": "paper-visual", "function": "paper-behavior"}


class HandoverTests(unittest.TestCase):
    def test_box_and_function_are_separate(self):
        expected = (
            (("package", "clear_report", "seen", "newly_observed_between_checks"),
             ("appearance", "unknown", "unknown", "no_positive_witness"),
             ("function", "unknown", "seen", "first_observed_receiving_gap")),
            1, ("d",),
        )
        for rows in permutations((A, B, C, D, A)):
            self.assertEqual(evaluate(rows, ITEM, PARCEL, METHODS), expected)

    def test_prior_positive_never_becomes_transport_cause(self):
        prior = replace(D, method="paper-behavior", observed=True)
        got = evaluate((prior, C), ITEM, PARCEL, METHODS)[0][2]
        self.assertEqual(got, ("function", "seen", "seen", "prior_observed"))

    def test_foreign_and_mixed(self):
        foreign = replace(B, target=ITEM)
        got = evaluate((A, foreign), ITEM, PARCEL, METHODS)
        self.assertEqual(got[0][0], ("package", "clear_report", "unknown", "no_positive_witness"))
        self.assertEqual(got[2], ("b",))
        mixed = replace(A, event="a2", observed=True)
        self.assertEqual(evaluate((A, mixed, B), ITEM, PARCEL, METHODS)[0][0][-1],
                         "resolve_mixed")

    def test_reject_invalid_or_id_conflict(self):
        for rr, mm in [
            ((A, replace(A, observed=True)), METHODS),
            ((replace(A, observed=1),), METHODS),
            ((replace(A, side="late"),), METHODS),
            ((A,), {"package": "paper-box"}),
        ]:
            with self.subTest(rr=rr, mm=mm), self.assertRaises(ValueError):
                evaluate(rr, ITEM, PARCEL, mm)

    def test_independent_tables(self):
        marks = {"seen": (True,), "clear_report": (False,), "mixed": (True, False),
                 "unknown": ()}
        expected = (
            ("prior_observed", "prior_observed", "resolve_mixed", "prior_observed"),
            ("newly_observed_between_checks", "no_positive_witness", "resolve_mixed", "no_positive_witness"),
            ("resolve_mixed", "resolve_mixed", "resolve_mixed", "resolve_mixed"),
            ("first_observed_receiving_gap", "no_positive_witness", "resolve_mixed", "no_positive_witness"),
        )
        count = 0
        for channel, di, ri in product(CHANNELS, range(4), range(4)):
            ds, rs = tuple(marks)[di], tuple(marks)[ri]
            rows = tuple(Observation(f"{side}-{i}", side, channel, TARGET[channel],
                                     METHODS[channel], seen)
                         for side, ms in (("dispatch", marks[ds]), ("receive", marks[rs]))
                         for i, seen in enumerate(ms))
            got = next(row for row in evaluate(rows, ITEM, PARCEL, METHODS)[0] if row[0] == channel)
            self.assertEqual(got, (channel, ds, rs, expected[di][ri]))
            count += 1
        self.assertEqual(count, 48)


if __name__ == "__main__":
    unittest.main(verbosity=2)
