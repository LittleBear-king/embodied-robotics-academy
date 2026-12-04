from fractions import Fraction as F
from itertools import combinations, product
import unittest

from sampling import accept_probability, binomial_zero


class SamplingTests(unittest.TestCase):
    def test_fixed_examples(self):
        self.assertEqual(accept_probability(20, 2, 5, 0), F(21, 38))
        self.assertEqual(accept_probability(6, 2, 2, 0, F(1, 2)), F(41, 60))
        self.assertEqual(accept_probability(6, 2, 2, 1), F(14, 15))

    def test_boundaries(self):
        self.assertEqual(accept_probability(8, 2, 0, 0), F(1))
        self.assertEqual(accept_probability(8, 0, 4, 0), F(1))
        self.assertEqual(accept_probability(8, 2, 8, 0), F(0))
        self.assertEqual(accept_probability(8, 2, 8, 0, F(1, 2)), F(1, 4))
        self.assertEqual(accept_probability(8, 2, 4, 4), F(1))

    def test_independent_subsets_and_masks(self):
        checks = 0
        for N in range(1, 7):
            for D, n in product(range(N+1), repeat=2):
                for c in range(n+1):
                    for masks in ((0,), (0, 1), (1,)):
                        hits, total = 0, 0
                        for chosen in combinations(range(N), n):
                            for choices in product(masks, repeat=n):
                                found = sum(k < D and visible for k, visible in zip(chosen, choices))
                                hits += found <= c
                                total += 1
                        self.assertEqual(accept_probability(N, D, n, c, F(sum(masks), len(masks))),
                                         F(hits, total))
                        checks += 1
        self.assertEqual(checks, 1383)

    def test_independent_thresholds(self):
        alpha, p = F(1, 20), F(1, 100)
        self.assertGreater(binomial_zero(298, p), alpha)
        self.assertLessEqual(binomial_zero(299, p), alpha)
        self.assertEqual(binomial_zero(0, p), F(1))
        self.assertEqual(binomial_zero(4, F(0)), F(1))
        self.assertEqual(binomial_zero(4, F(1)), F(0))

    def test_invalid_inputs(self):
        for args in (
            (0, 0, 0, 0), (6, 7, 2, 0), (6, 1, 9, 0), (6, 1, 2, 3),
            (6, 1, 2, True), (6, 1, 2, 0, F(-1, 2)), (6, 1, 2, 0, 0.5),
        ):
            with self.subTest(args=args), self.assertRaises(ValueError):
                accept_probability(*args)
        for args in ((-1, F(1, 3)), (4, True), (4, F(3, 2))):
            with self.subTest(args=args), self.assertRaises(ValueError):
                binomial_zero(*args)


if __name__ == "__main__":
    unittest.main(verbosity=2)
