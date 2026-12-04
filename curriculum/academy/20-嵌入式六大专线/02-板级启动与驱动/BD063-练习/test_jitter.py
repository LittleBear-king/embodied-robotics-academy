from itertools import product
from unittest import TestCase

from jitter import Point, compare, spacing


class PaperTiming(TestCase):
    def test_independent_grid(self):
        for first, step, index, lo, extra in product(range(3), range(1, 4),
                                                     range(3), range(5), range(3)):
            hi = lo + extra
            reference = first + step * index
            options = [p - reference for p in range(lo, hi+1)]
            v = compare("Q", first, step, Point("Q", index, lo, hi))
            self.assertEqual(v, (min(options), max(options)))

    def test_identical_arrival_does_not_bind_sample(self):
        self.assertEqual(compare("Q", 0, 10, None), None)
        self.assertEqual(compare("Q", 0, 10, Point("R", 1, 10, 10)), None)
        self.assertEqual(compare("Q", 0, 10, Point("Q", 1, 8, 12)), (-2, 2))

    def test_fixed_delay_zero_period_error(self):
        earlier, later = Point("Q", 1, 13, 13), Point("Q", 2, 23, 23)
        self.assertEqual(compare("Q", 0, 10, earlier), (3, 3))
        self.assertEqual(compare("Q", 0, 10, later), (3, 3))
        self.assertEqual(spacing("Q", 10, earlier, later), (0, 0))

    def test_gap_and_uncertainty_not_reindexed(self):
        a, b = Point("Q", 1, 11, 12), Point("Q", 3, 29, 31)
        self.assertEqual(spacing("Q", 10, a, b), (-3, 0))
        self.assertEqual(spacing("Q", 10, b, a), None)
        self.assertEqual(spacing("R", 10, a, b), None)
        with self.assertRaises(ValueError):
            Point("Q", 1, 3, 2)
