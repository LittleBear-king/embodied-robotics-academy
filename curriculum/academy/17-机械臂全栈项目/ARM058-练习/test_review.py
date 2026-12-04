import unittest
from fractions import Fraction as F
from itertools import product
from paper_review import Note, Evidence, assess


class EpochEvidence(unittest.TestCase):
    def test_regression_and_exact_boundary(self):
        old = Note("grid", 3, (10, 11), 17, (0, 1))
        new = Note("grid", 3, (16, 17), 17, (0, 1))
        self.assertEqual(assess(old), Evidence("unproven", 8, (-9, 10)))
        self.assertEqual(assess(new), Evidence("paper_only", 2, (-3, 4)))
        self.assertEqual(assess(old, max_age=7, blue=(20, 20)).status, "stale")
        self.assertEqual(assess(old, blue=(11, 11)).status, "unproven")
        self.assertEqual(assess(old, blue=(F(45, 4), 12)).status, "paper_only")
        self.assertEqual(assess(old, blue=(-11, -10)).status, "unproven")
        self.assertEqual(assess(old, blue=(-12, F(-41, 4))).status, "paper_only")

    def test_independent_extremes(self):
        runs = 0
        for low, width, h, v, p, b, r in product(
                (0, 1, 2), (0, 1), (0, 1, 2), (0, 1, F(3, 2)),
                (0, 1), (-4, 1, 8), (0, 1)):
            high = low+width
            rec = Note("grid", 3, (low, high), 3, (p, p+1))
            red_targets = tuple(x+(t-s)*u
                                for x, s, t, u in product(rec.position, rec.stamp,
                                                           (3, 3+h), (-v, v)))
            answer = assess(rec, now=3, horizon=h, pace=v, blue=(b, b+1), padding=r)
            self.assertEqual(answer.envelope, (min(red_targets), max(red_targets)))
            # Closed intervals intersect iff the greatest lower end is no
            # larger than the smallest upper end.
            lo = max(min(red_targets)-r, b)
            hi = min(max(red_targets)+r, b+1)
            self.assertEqual(answer.status, "unproven" if lo <= hi else "paper_only")
            runs += 1
        self.assertEqual(runs, 648)

    def test_clock_order_format(self):
        self.assertEqual(assess(None).status, "missing")
        for note, expected in (
            (Note("grid", 2, (16, 17), 17, (0, 0)), "clock"),
            (Note("foreign", 3, (16, 17), 17, (0, 0)), "clock"),
            (Note("grid", True, (16, 17), 17, (0, 0)), "clock"),
            (Note("grid", 3, (16, 18), 17, (0, 0)), "order"),
            (Note("grid", 3, (16, 17), 19, (0, 0)), "order"),
            (Note("grid", 3, (17, 16), 17, (0, 0)), "format"),
            (Note("grid", 3, (16, 17), 17, (1, 0)), "format"),
            (Note("grid", 3, (16, 17), 17., (0, 0)), "format"),
        ):
            self.assertEqual(assess(note).status, expected)

    def test_receipt_is_not_age_and_horizon_is_separate(self):
        observations = [Note("grid", 3, (14, 14), r, (0, 0)) for r in (14, 16, 18)]
        for pulse in observations:
            self.assertEqual(assess(pulse, horizon=4).age_upper, 4)
            self.assertEqual(assess(pulse, horizon=4).status, "unproven")
            self.assertEqual(assess(pulse, horizon=3).status, "paper_only")
        self.assertEqual(assess(observations[0], horizon=-1).status, "format")
