from fractions import Fraction as F
from itertools import combinations_with_replacement, product
from unittest import TestCase

from scan import Sample, skew, accept, turns


class ScanPaper(TestCase):
    def test_independent_window_grid(self):
        windows = list(combinations_with_replacement(range(4), 2))
        for (a,b), (c,d), limit in product(windows, windows, range(4)):
            interval = skew(Sample("Q", 0, "A", a,b), Sample("Q", 0, "B", c,d))
            outcomes = [y-x for x,y in product(range(a,b+1), range(c,d+1))]
            self.assertEqual(interval, (min(outcomes), max(outcomes)))
            checks = {abs(e) <= limit for e in outcomes}
            expected = {frozenset((True,)): "within", frozenset((False,)): "outside",
                        frozenset((True,False)): "undetermined"}
            self.assertEqual(accept(interval, limit), expected[frozenset(checks)])

    def test_same_bundle_does_not_force_zero(self):
        a = Sample("Q", 4, "A", 11, 12)
        b = Sample("Q", 4, "B", 14, 15)
        self.assertEqual(skew(a, b), (2, 4))
        self.assertEqual(skew(b, a), (-4, -2))
        self.assertEqual(turns(skew(a,b), F(1,8)), (F(1,4), F(1,2)))

    def test_evidence_scope_scan_and_channel(self):
        a = Sample("Q", 4, "A", 11, 12)
        for b in [None, Sample("R", 4, "B", 14, 15),
                  Sample("Q", 3, "B", 14, 15), Sample("Q", 4, "A", 14, 15)]:
            self.assertIsNone(skew(a,b))
        self.assertEqual(accept(None, 30), "unproved")

    def test_invalid_shapes(self):
        for args in [("", 0, "A", 0, 1), ("Q", True, "A", 0, 1),
                     ("Q", 0, "A", 2, 1)]:
            with self.assertRaises(ValueError):
                Sample(*args)
        with self.assertRaises(ValueError):
            turns((0, 1), 0.5)
