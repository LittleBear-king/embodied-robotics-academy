import itertools
import unittest
from fractions import Fraction

from budget import review


class BudgetReview(unittest.TestCase):
    def test_integer_oracle(self):
        spans = list(itertools.combinations_with_replacement(range(1, 7), 2))
        for resistance, capacitance, budget in itertools.product(spans, spans, range(1, 16)):
            minimum = resistance[0] * capacitance[0] * 69
            maximum = resistance[1] * capacitance[1] * 70
            scaled = 100 * budget
            expected = "supported" if scaled >= maximum else "exceeds" if scaled < minimum else "unresolved"
            self.assertEqual(review(resistance, capacitance, budget),
                             (expected, Fraction(minimum, 100), Fraction(maximum, 100)))

    def test_examples(self):
        self.assertEqual(review((3, 3), (4, 5), 11),
                         ("supported", Fraction(207, 25), Fraction(21, 2)))
        self.assertEqual(review((3, 3), (4, 5), 8)[0], "exceeds")
        self.assertEqual(review((3, 3), (4, 5), 10)[0], "unresolved")

    def test_boundary(self):
        self.assertEqual(review((1, 1), (1, 1), Fraction(70, 100))[0], "supported")
        self.assertEqual(review((1, 1), (1, 1), Fraction(69, 100))[0], "unresolved")
        self.assertEqual(review((1, 1), (1, 1), Fraction(68, 100))[0], "exceeds")

    def test_invalid(self):
        for interval, limit in (((4, 3), 1), ((0, 1), 2), ((1, 2), True)):
            with self.assertRaises(ValueError):
                review(interval, (1, 2), limit)


if __name__ == "__main__":
    unittest.main()
