"""Exact synthetic tabletop model. No hardware API, ratings, or assembly values."""
from fractions import Fraction as Q
import unittest


def forces(t, r, lanes):
    if not isinstance(lanes, int) or lanes < 1 or r <= 0:
        raise ValueError("invalid geometry")
    return (t / (r * lanes),) * lanes


def audit(t, r, loads):
    return t - r * sum(loads)


def proxy(t, r, n_bounds, mu_bounds):
    if r <= 0 or min(n_bounds) < 0 or n_bounds[0] > n_bounds[1]:
        raise ValueError("invalid normal load or geometry")
    if mu_bounds is None:
        return "unknown", None
    if min(mu_bounds) < 0 or mu_bounds[0] > mu_bounds[1]:
        raise ValueError("invalid friction evidence")
    caps = (r * n_bounds[0] * mu_bounds[0], r * n_bounds[1] * mu_bounds[1])
    d = abs(t)
    return ("below" if d < caps[0] else "above" if d > caps[1] else "overlap", caps)


class Tests(unittest.TestCase):
    def test_equal_vs_concentrated(self):
        t, r = Q(3, 5), Q(1, 100)
        self.assertEqual(forces(t, r, 4), (15,) * 4)
        self.assertEqual(forces(t, r, 1), (60,))
        self.assertEqual(audit(t, r, (60, 0, 0, 0)), 0)
        self.assertEqual(audit(t, r, (15, 15, 15, 0)), Q(3, 20))

    def test_sign(self):
        t, r = Q(-3, 5), Q(1, 100)
        self.assertEqual(audit(t, r, (-60, 0, 0, 0)), 0)
        self.assertEqual(audit(t, r, (60, 0, 0, 0)), Q(-6, 5))

    def test_different_radius(self):
        self.assertEqual(forces(Q(3, 5), Q(1, 50), 1), (30,))

    def test_interval(self):
        args = (Q(1, 50), (100, 150), (Q(1, 5), Q(3, 10)))
        for demand, label in ((Q(3, 10), "below"), (Q(3, 5), "overlap"),
                              (Q(-9, 10), "overlap"), (Q(1), "above")):
            self.assertEqual(proxy(demand, *args), (label, (Q(2, 5), Q(9, 10))))
        independent = [r * f for r in (Q(1, 50),) for f in
                       (20, 30, 30, 45)]
        self.assertEqual((min(independent), max(independent)), proxy(0, *args)[1])

    def test_unknown(self):
        self.assertEqual(proxy(Q(3, 5), Q(1, 50), (100, 150), None), ("unknown", None))

    def test_bad_geometry(self):
        with self.assertRaises(ValueError):
            forces(Q(3, 5), 0, 4)
        with self.assertRaises(ValueError):
            forces(Q(3, 5), Q(1, 100), 0)

    def test_mixed_paths_underdetermined(self):
        t, r = Q(3, 5), Q(1, 100)
        self.assertEqual(t - Q(2, 5) - r * 20, 0)
        self.assertEqual(t - Q(1, 10) - r * 50, 0)
        self.assertNotEqual(20, 50)


if __name__ == "__main__":
    unittest.main(verbosity=2)
