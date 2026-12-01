"""Synthetic oscillators: standard library, no files or devices."""
from math import isfinite, pi, sqrt
import unittest


def angular(m, k):
    if not all(isfinite(x) and x > 0 for x in (m, k)):
        raise ValueError("requires positive finite mass and stiffness")
    return sqrt(k / m)


def magnification(r, damping):
    if not all(isfinite(x) and x >= 0 for x in (r, damping)):
        raise ValueError("nonnegative finite inputs required")
    denominator = (1 - r*r)**2 + (2*damping*r)**2
    return float("inf") if denominator == 0 else 1 / sqrt(denominator)


def apply_stiffness(k_base, k_link, u1, u2):
    return (k_base*u1 + k_link*(u1-u2), k_base*u2 + k_link*(u2-u1))


class Tests(unittest.TestCase):
    def test_baseline_mass_k(self):
        self.assertAlmostEqual(angular(2, 200), 10)
        self.assertAlmostEqual(angular(8, 200), 5)
        self.assertAlmostEqual(angular(2, 800), 20)
        self.assertAlmostEqual(angular(8, 800), 10)
        self.assertAlmostEqual(angular(2, 200)/(2*pi), 1.5915494309189535)

    def test_force_response(self):
        self.assertEqual(magnification(0, 0.1), 1)
        self.assertAlmostEqual(magnification(1, 0.1), 5)
        self.assertAlmostEqual(magnification(1, 0.2), 2.5)
        self.assertEqual(magnification(1, 0), float("inf"))

    def test_eigen_residual(self):
        m, ground, link = 2, 200, 300
        for shape, f2 in [((1, 1), 100), ((1, -1), 400)]:
            ku = apply_stiffness(ground, link, *shape)
            self.assertEqual(ku, tuple(f2*m*x for x in shape))

    def test_syms_excitation(self):
        dot = lambda u, f: sum(a*b for a, b in zip(u, f))
        self.assertEqual(dot((1, -1), (1, 1)), 0)
        self.assertEqual(dot((1, -1), (1, 0)), 1)
        self.assertEqual(dot((1, 1), (1, -1)), 0)

    def test_invalid(self):
        for args in [(0, 200), (2, 0), (2, -1), (float("nan"), 1)]:
            with self.assertRaises(ValueError):
                angular(*args)
        with self.assertRaises(ValueError):
            magnification(-1, 0.1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
