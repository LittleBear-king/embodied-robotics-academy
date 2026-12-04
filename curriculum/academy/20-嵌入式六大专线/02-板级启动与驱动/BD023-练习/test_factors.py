import itertools
import unittest
from fractions import Fraction

from factors import judge, source_interval


class RangeReview(unittest.TestCase):
    def test_grid(self):
        hits = []
        for r, n, p in itertools.product(range(1, 5), range(8, 21), range(1, 9)):
            expected = tuple(label for label, lo, numerator, denominator, hi in (
                ("pfd", 6, 24, r, 12),
                ("vco", 96, 24*n, r, 240),
                ("output", 24, 24*n, r*p, 72),
            ) if not lo*denominator <= numerator <= hi*denominator)
            errors, values, exact = judge(r, n, p)
            self.assertEqual(errors, expected)
            self.assertEqual(exact, 24*n == 48*r*p)
            if exact and not errors:
                hits.append((r, n, p))
        self.assertEqual(hits, [(2, 8, 2), (2, 12, 3), (2, 16, 4), (2, 20, 5), (3, 12, 2), (3, 18, 3), (4, 16, 2)])

    def test_cases(self):
        self.assertEqual(judge(2, 8, 2), ((), (12, 96, 48), True))
        self.assertEqual(judge(1, 8, 4), (("pfd",), (24, 192, 48), True))
        self.assertEqual(judge(3, 8, 2), (("vco",), (8, 64, 32), False))
        self.assertEqual(judge(2, 18, 3), ((), (12, 216, 72), False))
        self.assertEqual(judge(3, 13, 3)[1][-1], Fraction(104, 3))
        self.assertEqual(judge(True, 8, 2), (("fields",), None, None))

    def test_source_bounds(self):
        self.assertEqual(source_interval(2, 8, 2), (24, 24))
        self.assertEqual(source_interval(2, 12, 3), (16, 24))
        self.assertEqual(source_interval(3, 18, 3), (18, 36))
        self.assertEqual(source_interval(1, 8, 4), (12, 12))
        self.assertIsNone(source_interval(1, 8, 8))

    def test_boundary_oracle(self):
        for r, n, p in ((2, 8, 2), (2, 12, 3), (3, 18, 3)):
            lo, hi = source_interval(r, n, p)
            for f in range(10, 51):
                self.assertEqual(not judge(r, n, p, f)[0], lo <= f <= hi)


if __name__ == "__main__":
    unittest.main()
