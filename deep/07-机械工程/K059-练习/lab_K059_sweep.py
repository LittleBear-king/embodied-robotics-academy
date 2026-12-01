"""Exact arithmetic on invented length/ratio grid, not a sizing tool."""
from fractions import Fraction as F
from itertools import product
import unittest


def margins(l, n, near=F(1, 2), far=F(11, 5), load=4, speed=2, cap=9):
    if not 0 < l or not 0 < n or not 0 < near <= far or min(load, speed, cap) < 0:
        raise ValueError("bad fictitious case")
    distal = F(4, 5)*l
    return (near-abs(l-distal), l+distal-far,
            F(4, 5)*n*3-load*(l+distal), cap-n*speed)


LENGTHS = (F(1), F(5, 4), F(3, 2))
RATIOS = (3, 4, 5)


def feasible(**changes):
    return {pair for pair in product(LENGTHS, RATIOS) if min(margins(*pair, **changes)) >= 0}


class Tests(unittest.TestCase):
    def test_baseline(self):
        self.assertEqual(feasible(), {(F(5, 4), 4)})
        self.assertEqual(margins(F(5, 4), 4), (F(1, 4), F(1, 20), F(3, 5), 1))

    def test_speed_tradeoff(self):
        a = margins(F(3, 2), 4)
        b = margins(F(3, 2), 5)
        self.assertLess(a[2], 0)
        self.assertGreater(b[2], 0)
        self.assertLess(b[3], 0)

    def test_local_perturbations(self):
        self.assertEqual(feasible(far=F(23, 10)), set())
        self.assertEqual(feasible(load=3), {(F(5, 4), 3), (F(5, 4), 4), (F(3, 2), 4)})

    def test_inner_radius_and_equality(self):
        self.assertLess(margins(F(5, 4), 4, near=F(1, 5))[0], 0)
        self.assertIn((F(5, 4), 4), feasible(far=F(9, 4)))

    def test_invalid(self):
        with self.assertRaises(ValueError):
            margins(F(0), 4)
        with self.assertRaises(ValueError):
            margins(F(5, 4), 4, near=2, far=1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
