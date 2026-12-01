#!/usr/bin/env python3
"""Synthetic, offline axial compliance checks. Python standard library only."""
from math import isclose, isfinite, pi
import unittest


def area(d):
    if not isfinite(d) or d <= 0:
        raise ValueError("diameter must be finite and positive")
    return pi * d**2 / 4


def response(force, length, section, modulus):
    """N, mm, mm², MPa -> MPa, strain, mm, N/mm."""
    if not isfinite(force) or any(not isfinite(x) or x <= 0 for x in (length, section, modulus)):
        raise ValueError("invalid axial input")
    stiffness = modulus * section / length
    stress = force / section
    return stress, stress / modulus, force / stiffness, stiffness


def fit_force_slope(samples):
    """OLS slope and intercept for force versus displacement (mm, N)."""
    xbar = sum(x for x, _ in samples) / len(samples)
    fbar = sum(f for _, f in samples) / len(samples)
    variance = sum((x - xbar)**2 for x, _ in samples)
    slope = sum((x - xbar) * (f - fbar) for x, f in samples) / variance
    return slope, fbar - slope * xbar


class AxialChecks(unittest.TestCase):
    def test_units_and_hand_reference(self):
        stress, strain, delta, k = response(80, 60, area(4), 3000)
        self.assertAlmostEqual(stress, 20 / pi)
        self.assertAlmostEqual(strain, 1 / (150*pi))
        self.assertAlmostEqual(delta, 0.4 / pi)
        self.assertAlmostEqual(k, 200*pi)
        k_si = 3e9 * pi * (0.004**2) / 4 / 0.06
        self.assertTrue(isclose(k_si, 1000*k))
        self.assertTrue(isclose(80/k_si, delta/1000))

    def test_double_diameter_same_force_vs_same_displacement(self):
        s, e, d, k = response(80, 60, area(4), 3000)
        s2, e2, d2, k2 = response(80, 60, area(8), 3000)
        self.assertTrue(all(isclose(4*y, x) for x, y in ((s, s2), (e, e2), (d, d2))))
        self.assertAlmostEqual(k2/k, 4)
        s3, e3, d3, _ = response(k2*d, 60, area(8), 3000)
        self.assertTrue(all(isclose(x, y) for x, y in ((s,s3), (e,e3), (d,d3))))

    def test_series_energy_balance(self):
        f = 80
        a = response(f, 42, area(4), 3000)
        b = response(f, 18, area(3), 3000)
        delta = a[2] + b[2]
        self.assertAlmostEqual(delta, 0.4933333333333333 / pi)
        self.assertAlmostEqual(f/delta, 1/(1/a[3]+1/b[3]))
        self.assertAlmostEqual(0.5*f*delta, 0.5*a[3]*a[2]**2 + 0.5*b[3]*b[2]**2)

    def test_parallel_preload_preserves_equilibrium(self):
        k1, k2, mismatch, force = 600, 400, 0.05, 80
        displacement = (force+k2*mismatch)/(k1+k2)
        f1, f2 = k1*displacement, k2*(displacement-mismatch)
        self.assertAlmostEqual(f1, 60)
        self.assertAlmostEqual(f2, 20)
        self.assertAlmostEqual(f1+f2, force)
        unloaded = k2*mismatch/(k1+k2)
        self.assertAlmostEqual(k1*unloaded, 12)
        self.assertAlmostEqual(k2*(unloaded-mismatch), -12)

    def test_fixtures_bias_apparent_slope(self):
        zero = 0.04
        forces = (0, 20, 40, 60, 80)
        rod = fit_force_slope([(zero+f/600, f) for f in forces])
        assembled = fit_force_slope([(zero+f/600+f/1200, f) for f in forces])
        self.assertAlmostEqual(rod[0], 600)
        self.assertAlmostEqual(assembled[0], 400)
        self.assertAlmostEqual(-assembled[1]/assembled[0], zero)

    def test_invalid_inputs_and_formal_sign(self):
        for d in (-1, 0, float("nan"), float("inf")):
            with self.assertRaises(ValueError):
                area(d)
        for args in ((80, 0, 12, 3000), (80, 60, -12, 3000), (80, 60, 12, 0),
                     (float("nan"), 60, 12, 3000)):
            with self.assertRaises(ValueError):
                response(*args)
        s, e, dx, k = response(-80, 60, area(4), 3000)
        self.assertTrue(s < 0 and e < 0 and dx < 0 and k > 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
