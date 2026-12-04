from fractions import Fraction as F
from itertools import product
import unittest

from control_chart import Limits, build, signals, ewma

BASE = ((48, 50), (49, 51), (50, 52), (49, 51))


class ControlTests(unittest.TestCase):
    def test_frozen_table(self):
        reference = build(BASE)
        self.assertEqual(reference, Limits(F(1156, 25), F(1344, 25), 0, F(3267, 500)))
        for pair, expected in [
            ((49, 51), (False, False)),
            ((53, 55), (True, False)),
            ((46, 54), (False, True)),
            ((52, 60), (True, True)),
        ]:
            with self.subTest(pair=pair):
                self.assertEqual(signals(reference, pair), expected)

    def test_stale_baseline_not_reestimated(self):
        previous = build(BASE)
        suspect = (53, 55)
        self.assertEqual(signals(previous, suspect), (True, False))
        included = build(BASE + (suspect,))
        self.assertEqual(included.upper_mean, F(1364, 25))
        self.assertEqual(signals(included, suspect), (False, False))
        self.assertEqual(signals(previous, suspect), (True, False))

    def test_bad_inputs(self):
        for baseline in ((), ((1, 2),), ((1, 1), (2, 2)), ((0, 1), (True, 2))):
            with self.subTest(baseline=baseline), self.assertRaises(ValueError):
                build(baseline)
        for pair in ((1,), (1, True), (1, 2, 3)):
            with self.subTest(pair=pair), self.assertRaises(ValueError):
                signals(build(BASE), pair)

    def test_strict_limit_equality(self):
        self.assertEqual(signals(Limits(0, 2, 0, 2), (1, 3)), (False, False))
        self.assertEqual(signals(Limits(0, 2, 0, 2), (2, 3)), (True, False))
        self.assertEqual(signals(Limits(0, 2, 0, 2), (-2, 2)), (False, True))

    def test_independent_integer_grid(self):
        checked = 0
        for a, b, c, d, e, f in product(range(-2, 3), repeat=6):
            r = abs(a-b)+abs(c-d)
            if r == 0:
                continue
            mean_out = 1000 * abs(2*(e+f)-(a+b+c+d)) > 3760 * r
            range_out = 2000 * abs(e-f) > 3267 * r
            self.assertEqual(signals(build(((a, b), (c, d))), (e, f)),
                             (mean_out, range_out))
            checked += 1
        self.assertEqual(checked, 15000)

    def test_ewma(self):
        self.assertEqual(ewma(50, F(1, 2), (52, 52, 52, 52)),
                         (F(51), F(103, 2), F(207, 4), F(415, 8)))
        for weight in (F(0), F(11, 10)):
            with self.subTest(weight=weight), self.assertRaises(ValueError):
                ewma(50, weight, (52,))

    def test_ewma_direct_expansion(self):
        for data in product(range(-2, 3), repeat=3):
            for w in (F(1, 4), F(1, 2), F(1)):
                q = 1 - w
                expected = tuple(q**t * 12 + sum(w*q**(t-j)*data[j-1]
                                                for j in range(1, t+1))
                                 for t in range(1, 4))
                self.assertEqual(ewma(12, w, data), expected)


if __name__ == "__main__":
    unittest.main(verbosity=2)
