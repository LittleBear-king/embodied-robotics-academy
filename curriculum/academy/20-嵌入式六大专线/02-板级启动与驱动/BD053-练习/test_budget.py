from fractions import Fraction as F
from itertools import product
from unittest import TestCase

from budget import Leg, Budget, summarize, feasible


class PeriodBudget(TestCase):
    def test_exact_and_ties(self):
        legs = (Leg("high", F(2, 5), 4), Leg("low", F(3, 5), 4),
                Leg("return", F(2, 5), 5), Leg("other", F(1), F(25, 2)))
        self.assertEqual(summarize(legs), Budget(F(25, 2), F(2, 25), ("return", "other"), ()))
        self.assertEqual(feasible(legs, F(25, 2)), "covered")
        self.assertEqual(feasible(legs, 12), "outside")

    def test_independent_cross_product_grid(self):
        for a, b, cost1, cost2, period in product(range(1, 5), range(1, 5), range(1, 4),
                                                    range(1, 4), range(1, 9)):
            legs = (Leg("H", F(a, a+b), cost1), Leg("L", F(b, a+b), cost2))
            expected = "covered" if a*period >= cost1*(a+b) and b*period >= cost2*(a+b) else "outside"
            self.assertEqual(feasible(legs, period), expected)

    def test_unknown_not_waived_and_known_failure(self):
        legs = (Leg("known", F(1, 2), 2), Leg("pending", None, 1))
        self.assertEqual(summarize(legs), Budget(F(4), None, ("known",), ("pending",)))
        self.assertEqual(feasible(legs, 4), "undetermined")
        self.assertEqual(feasible(legs, 3), "outside")
        self.assertEqual(summarize(()), Budget(None, None, (), ()))

    def test_validation(self):
        for share, need in [(F(0), 1), (F(3, 2), 1), (F(1), 0), (0.5, 1), (F(1), True)]:
            with self.assertRaises(ValueError):
                Leg("X", share, need)
        with self.assertRaises(ValueError):
            summarize((Leg("X", F(1, 2), 2), Leg("X", F(1, 2), 2)))
        with self.assertRaises(ValueError):
            feasible((), -1)
