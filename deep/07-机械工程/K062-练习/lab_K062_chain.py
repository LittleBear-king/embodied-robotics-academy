"""Invented dimensions and variance sensitivity; no manufacturing inputs."""
from itertools import product
import unittest

C = (1, 1, -1, -1)
L = ((98, 102), (26, 34), (78, 82), (36, 44))
VAR = (1, 4, 1, 4)


def worst(coeff, limits):
    if not coeff or len(coeff) != len(limits) or any(lo > hi for lo, hi in limits):
        raise ValueError("invalid interval chain")
    endpoints = [sorted((c*lo, c*hi)) for c, (lo, hi) in zip(coeff, limits)]
    return tuple(map(sum, zip(*endpoints)))


def variance(coeff, variances, known_covariances=()):
    if not coeff or len(coeff) != len(variances) or any(v < 0 for v in variances):
        raise ValueError("invalid variance inputs")
    result = sum(c*c*v for c, v in zip(coeff, variances))
    seen = set()
    for i, j, cov in known_covariances:
        if not 0 <= i < j < len(coeff) or (i, j) in seen or cov*cov > variances[i]*variances[j]:
            raise ValueError("invalid covariance term")
        seen.add((i, j))
        result += 2*coeff[i]*coeff[j]*cov
    if result < 0:
        raise ValueError("negative model variance")
    return result


class Tests(unittest.TestCase):
    def test_worst_and_all_vertices(self):
        sums = [sum(c*x for c, x in zip(C, row)) for row in product(*L)]
        self.assertEqual(worst(C, L), (-2, 22))
        self.assertEqual((min(sums), max(sums)), (-2, 22))

    def test_independent_assumption(self):
        self.assertEqual(variance(C, VAR), 10)
        self.assertEqual(variance(tuple(-x for x in C), VAR), 10)

    def test_correlation_opposite_and_same_sign(self):
        self.assertEqual(variance(C, VAR, [(0, 2, 1)]), 8)
        self.assertEqual(variance(C, VAR, [(0, 1, 2)]), 14)

    def test_standard_deviation_not_worst_bound(self):
        self.assertGreater(22-10, variance(C, VAR)**0.5)
        self.assertLess(-2, 10-variance(C, VAR)**0.5)

    def test_invalid(self):
        with self.assertRaises(ValueError):
            worst((1, -1), ((7, 5), (1, 2)))
        with self.assertRaises(ValueError):
            variance(C, VAR, [(0, 2, 2)])


if __name__ == "__main__":
    unittest.main(verbosity=2)
