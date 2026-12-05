from fractions import Fraction as F
from itertools import product
import unittest
from paper_channel import classify, Proof


def half_space(a, r, h, c, e, s, d, level, strict):
    for lo, hi, intercept, gradient in ((0, min(h, d), a+c*h, -c), (h, d, a, 0)):
        if lo > hi:
            continue
        for side in (-1, 1):
            b, m = intercept-r+side*e-level, gradient+side*s
            if m == 0:
                if (b < 0 if strict else b <= 0):
                    return True
                continue
            root = -F(b)/m
            if (lo < root if strict else lo <= root) if m > 0 else (
                    hi > root if strict else hi >= root):
                return True
    return False


class ChannelPaper(unittest.TestCase):
    def test_named_counterexamples(self):
        self.assertEqual(classify(3, 2, 1, 2, F(3, 2), 0, 2),
                         Proof(F(-1, 2), 1, "interference"))
        self.assertEqual(classify(3, 2, 1, 2, 2, F(-1, 2), 4),
                         Proof(F(-1, 2), 1, "interference"))
        self.assertEqual(classify(3, 2, 0, 0, 0, F(1, 2), 2), Proof(0, 2, "touch"))

    def test_independent_half_space(self):
        n = 0
        for a, r, h, c, e, s, d in product(
            (1, 3), (1, 2), (0, 1, 3), (0, F(1, 2), 2), (-2, -1, 0, 1, 2),
            (-1, F(-1, 2), 0, F(1, 2), 1), (0, F(1, 2), 1, 4)
        ):
            p = (a, r, h, c, e, s, d)
            result = classify(*p)
            expected = ("interference" if half_space(*p, 0, True) else
                        "touch" if half_space(*p, 0, False) else "separated")
            self.assertEqual(result.status, expected)
            self.assertFalse(half_space(*p, result.clearance, True))
            self.assertTrue(half_space(*p, result.clearance, False))
            self.assertEqual(result, classify(a, r, h, c, -e, -s, d))
            n += 1
        self.assertEqual(n, 3600)

    def test_zero_depth_and_knot_ties(self):
        self.assertEqual(classify(3, 2, 1, 2, 3, F(1, 2), 0), Proof(0, 0, "touch"))
        self.assertEqual(classify(3, 2, 0, 0, 0, 0, 2), Proof(1, 0, "separated"))
        self.assertEqual(classify(3, 2, 3, 2, 0, 0, 1), Proof(5, 1, "separated"))

    def test_domain(self):
        for args in ((0, 1, 0, 0, 0, 0, 0), (1, 0, 0, 0, 0, 0, 0),
                     (3, 2, -1, 0, 0, 0, 1), (3, 2, 0, -1, 0, 0, 1),
                     (3, 2, 0, 0, 0, True, 1), (3, 2, 0, 0, 0, .5, 1),
                     (3, 2, 0, 0, 0, 0, -1)):
            with self.assertRaises(ValueError):
                classify(*args)
