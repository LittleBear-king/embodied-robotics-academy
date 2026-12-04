from fractions import Fraction as F
from itertools import product
from unittest import TestCase

from settle import halves, decide, error_after


class SettleTest(TestCase):
    def test_independent_cross_products(self):
        for a, b, c, d in product(range(1, 7), range(1, 5), range(1, 5), range(1, 4)):
            expected = next(k for k in range(8) if a*d <= b*c*(1 << k))
            self.assertEqual(halves(F(a, b), F(c, d)), expected)

    def test_budget_window_grid(self):
        for low, high, budget in product(range(1, 5), range(1, 5), range(12)):
            if low > high:
                continue
            outcomes = {2*h <= budget for h in range(low, high + 1)}
            expected = {frozenset({True}): "covered", frozenset({False}): "outside",
                        frozenset({True, False}): "undetermined"}
            self.assertEqual(decide(4, 1, (low, high), budget), expected[frozenset(outcomes)])

    def test_exact_halves_not_a_rate_assumption(self):
        self.assertEqual(halves(4, 1), 2)
        self.assertEqual(error_after(4, 2), 1)
        self.assertEqual(decide(4, 1, (2, 3), 6), "covered")
        self.assertEqual(decide(4, 1, (2, 3), 3), "outside")
        self.assertEqual(decide(4, 1, (2, 3), 5), "undetermined")
        self.assertEqual(decide(4, 1, None, 6), "unproved")

    def test_invalid_inputs(self):
        for initial, cap in [(-1, 1), (1, 0), (0.5, 2), (True, 1)]:
            with self.assertRaises(ValueError):
                halves(initial, cap)
        with self.assertRaises(ValueError):
            decide(4, 1, (3, 2), 6)
