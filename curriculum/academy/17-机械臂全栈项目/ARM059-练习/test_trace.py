from fractions import Fraction as F
from itertools import product
import unittest
from paper_trace import trace


class PaperCheck(unittest.TestCase):
    def test_named_rows(self):
        rows = trace((0, 2, 4, 4, 1, 0, -3, -4, 0), 1, 2)
        for tick, expected in {
            4: (10, 6, 4, 4, 2, 6),
            5: (11, 10, 6, 1, 4, 5),
            6: (11, 11, 7, 0, 4, 4),
            8: (4, 8, 5, -4, 3, -1),
            9: (4, 4, 3, 0, 1, 1),
        }.items():
            r = rows[tick]
            self.assertEqual((r.reference, r.shifted, r.observed, r.delay,
                              r.limited, r.residual), expected)

    def test_independent_signed_areas(self):
        runs = 0
        for ds in product((-3, -1, 0, 1, 3), repeat=4):
            for lag, cap in product(range(6), (F(0), F(1), F(3, 2), F(4))):
                base = F(11, 3)
                for k, row in enumerate(trace(ds, lag, cap, base)):
                    consumed = max(k-lag, 0)
                    positive_area = sum(min(x, cap) for x in ds[:consumed] if x > 0)
                    negative_area = sum(min(-x, cap) for x in ds[:consumed] if x < 0)
                    observed = base + positive_area - negative_area
                    delay = sum(ds[consumed:k])
                    missing = sum(ds[:consumed]) - (positive_area-negative_area)
                    self.assertEqual((row.observed, row.delay, row.limited),
                                     (observed, delay, missing))
                    self.assertEqual(row.residual, delay + missing)
                    runs += 1
        self.assertEqual(runs, 75000)

    def test_cancellation_and_limit_edge(self):
        r = trace((4, -4, 0), 1, 2)
        self.assertEqual(r[-1].residual, 0)
        self.assertEqual(sum(abs(x.read_increment-x.used_increment) for x in r), 4)
        exact_edge = trace((2, -2), 0, 2)
        self.assertTrue(all(row.residual == row.limited == row.delay == 0 for row in exact_edge))
        self.assertEqual(trace((), 1, 0, F(2, 3))[0].observed, F(2, 3))

    def test_format(self):
        for lag in (True, -1, F(1), None):
            with self.assertRaises(ValueError):
                trace((1, 1), lag, 1)
        for cap in (-1, True, None, 1.5):
            with self.assertRaises(ValueError):
                trace((1, 1), 0, cap)
        with self.assertRaises(ValueError):
            trace((0, 1.75), 0, 2)
