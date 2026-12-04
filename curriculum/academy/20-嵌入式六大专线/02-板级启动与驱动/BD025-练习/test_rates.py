import itertools
import unittest
from fractions import Fraction

from rates import rates, updates


class ClockReview(unittest.TestCase):
    def test_frequency_oracle(self):
        for d, mode, s, top in itertools.product((1, 2, 4), ("direct", "conditional"), range(1, 5), range(8)):
            boost = 2 if mode == "conditional" and d != 1 else 1
            bus, kernel, count, event = rates(96, d, mode, s, top)
            self.assertEqual((bus*d, kernel*d, count*d*s, event*d*s*(top+1)),
                             (96, 96*boost, 96*boost, 96*boost))

    def test_counter_oracle(self):
        for top in range(8):
            for start in range(top+1):
                expected, counter = [], start
                for edge in range(1, 26):
                    if counter == top:
                        expected.append(edge)
                        counter = 0
                    else:
                        counter += 1
                got = updates(top, start, 25)
                self.assertEqual(got, tuple(expected))

    def test_counterexamples(self):
        self.assertEqual(rates(96, 2, "direct", 4, 3), (48, 48, 12, 3))
        self.assertEqual(rates(96, 2, "conditional", 4, 3), (48, 96, 24, 6))
        self.assertEqual(rates(96, 4, "conditional", 4, 3), (24, 48, 12, 3))
        self.assertEqual(rates(96, 1, "direct", 4, 3), rates(96, 1, "conditional", 4, 3))
        self.assertEqual(updates(3, 2, 10), (2, 6, 10))
        self.assertEqual(rates(Fraction(95, 2), 4, "direct", 3, 3)[-1], Fraction(95, 96))

    def test_invalid(self):
        for args in ((0, 1, "direct", 1, 0), (96, 3, "direct", 1, 0),
                     (96, 1, "unspecified", 1, 0), (96, 1, "direct", 0, 1)):
            with self.assertRaises(ValueError):
                rates(*args)
        with self.assertRaises(ValueError):
            updates(3, 4, 5)


if __name__ == "__main__":
    unittest.main()
