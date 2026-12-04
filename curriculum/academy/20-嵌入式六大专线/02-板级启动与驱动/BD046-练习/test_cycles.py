from itertools import combinations, product
from unittest import TestCase

from cycles import Result, newest, age


class Replay(TestCase):
    def test_latest_independent_reverse_scan(self):
        for mask in range(1 << 5):
            events = tuple(Result("A", i, 4, i, i, i)
                           for i in range(5) if mask >> i & 1)
            for mark in range(5):
                expected = next((i for i in range(mark, -1, -1)
                                 if mask >> i & 1), None)
                self.assertEqual(newest(events, "A", mark, True),
                                 None if expected is None else
                                 Result("A", expected, 4, expected,
                                        expected, expected))

    def test_age_independent_grid(self):
        intervals = tuple(combinations(range(6), 2)) + tuple((i, i) for i in range(6))
        for (lo, hi), use, cap in product(intervals, range(6), range(6)):
            row = Result("A", 1, 4, lo, hi, hi)
            seen = {0 <= use-t <= cap for t in range(lo, hi+1)}
            expected = "unknown" if use < hi else {
                frozenset((True,)): "fresh",
                frozenset((False,)): "stale",
                frozenset((True, False)): "ambiguous"}[frozenset(seen)]
            self.assertEqual(age(row, use, cap), expected)

    def test_flat_signal_distinct_and_partial_history(self):
        old = Result("A", 7, 42, 1, 2, 3)
        new = Result("A", 8, 42, 8, 9, 10)
        wrong = Result("B", 8, 66, 8, 9, 10)
        events = (old, wrong, new)
        self.assertEqual(newest(events, "A", 9, True), old)
        self.assertEqual(newest(events, "A", 10, True), new)
        self.assertIsNone(newest(events, "A", 10, False))
        self.assertEqual(age(old, 11, 3), "stale")
        self.assertEqual(age(new, 11, 3), "fresh")

    def test_duplicates_do_not_break_ties_by_input_order(self):
        first = Result("A", 7, 10, 1, 2, 3)
        conflicting = Result("A", 8, 11, 1, 2, 3)
        self.assertIsNone(newest((first, conflicting), "A", 3, True))
        self.assertIsNone(newest((conflicting, first), "A", 3, True))
        self.assertIsNone(newest((first, first), "A", 3, True))
        self.assertEqual(age(None, 11, 3), "unknown")
