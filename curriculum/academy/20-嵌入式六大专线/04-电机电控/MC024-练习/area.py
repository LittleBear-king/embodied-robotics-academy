"""Inert equal-tick model, no devices, configuration, or wall clock."""
from fractions import Fraction
from itertools import product
import unittest


def calculate(period, high_ticks, blank, signs, low=-2, high=4):
    if any(type(x) is not int for x in (period, high_ticks, blank, low, high)):
        raise ValueError("integers")
    if not (0 < high_ticks < period and 0 <= blank <= min(high_ticks, period-high_ticks)
            and low < high):
        raise ValueError("domain")
    if len(signs) != 2 or any(type(s) is not int or s not in (-1, 1) for s in signs):
        raise ValueError("sign")
    clamp_up, clamp_down = (low if s == 1 else high for s in signs)
    ideal = [high] * high_ticks + [low] * (period - high_ticks)
    actual = list(ideal)
    actual[:blank] = [clamp_up] * blank
    actual[high_ticks:high_ticks + blank] = [clamp_down] * blank
    return ideal, actual, Fraction(sum(actual) - sum(ideal), period)


def possible(period, high_ticks, blank, pair_options, low=-2, high=4):
    if not pair_options:
        raise ValueError("missing sign scenarios")
    return frozenset(calculate(period, high_ticks, blank, s, low, high)[2] for s in pair_options)


class Lab(unittest.TestCase):
    def test_gold(self):
        self.assertEqual(calculate(10, 4, 1, (1, 1)),
                         ([4]*4 + [-2]*6, [-2]+[4]*3+[-2]*6, Fraction(-3, 5)))
        self.assertEqual(calculate(10, 4, 1, (-1, -1)),
                         ([4]*4 + [-2]*6, [4]*5+[-2]*5, Fraction(3, 5)))
        self.assertEqual(calculate(10, 4, 1, (1, -1))[2], 0)
        self.assertEqual(calculate(10, 4, 1, (-1, 1))[2], 0)
        self.assertEqual(calculate(8, 2, 2, (1, 1))[1], [-2]*8)
        self.assertEqual(calculate(10, 4, 0, (1, 1))[2], 0)

    def test_evidence_and_reject(self):
        self.assertEqual(possible(10, 4, 1, [(1, 1), (-1, -1)]),
                         {Fraction(-3, 5), Fraction(3, 5)})
        self.assertEqual(possible(10, 4, 1, list(product((-1, 1), repeat=2))),
                         {Fraction(-3, 5), 0, Fraction(3, 5)})
        for args in ((0, 0, 0, (1, 1)), (10, 0, 0, (1, 1)), (10, 10, 0, (1, 1)),
                     (10, 2, 3, (1, 1)), (10, 2, -1, (1, 1)),
                     (10, 2, 1, (0, 1)), (10, 2, 1, (True, 1)),
                     (10, 2, 1, (1, 1), 4, 4)):
            with self.assertRaises(ValueError):
                calculate(*args)
        with self.assertRaises(ValueError):
            possible(10, 4, 1, [])

    def test_independent_area_ledger(self):
        n = 0
        for p in range(2, 15):
            for k in range(1, p):
                for d in range(min(k, p-k)+1):
                    for s in product((-1, 1), repeat=2):
                        ideal, actual, delta = calculate(p, k, d, s)
                        high_expected = k - d * (s[0] == 1) + d * (s[1] == -1)
                        self.assertEqual(len(ideal), p)
                        self.assertEqual(len(actual), p)
                        self.assertEqual(ideal.count(4), k)
                        self.assertEqual(actual.count(4), high_expected)
                        self.assertEqual(delta, -Fraction(6*d*(s[0]+s[1]), 2*p))
                        n += 1
        self.assertEqual(n, 1372)


if __name__ == "__main__":
    unittest.main()
