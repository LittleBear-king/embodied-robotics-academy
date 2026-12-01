"""Invented gauge intervals in abstract ticks; not fit recommendations."""
from itertools import product
import unittest


def limits(nominal, lower_offset, upper_offset):
    low, high = nominal+lower_offset, nominal+upper_offset
    if low <= 0 or high < low:
        raise ValueError("invalid diameter limits")
    return low, high


def clearance(hole, shaft):
    if any(lo <= 0 or hi < lo for lo, hi in (hole, shaft)):
        raise ValueError("invalid interval")
    return hole[0]-shaft[1], hole[1]-shaft[0]


def contact_class(interval):
    lo, hi = interval
    if lo > hi:
        raise ValueError("invalid clearance limits")
    if lo > 0:
        return "strict-clearance"
    if hi < 0:
        return "strict-interference"
    if lo < 0 < hi:
        return "mixed-sign"
    return "zero-boundary"


class Tests(unittest.TestCase):
    cases = (
        ((101, 103), (97, 99), (2, 6), "strict-clearance"),
        ((99, 102), (100, 103), (-4, 2), "mixed-sign"),
        ((97, 99), (100, 102), (-5, -1), "strict-interference"),
    )

    def test_three_cases_and_corners(self):
        for h, s, bounds, tag in self.cases:
            with self.subTest(bounds=bounds):
                self.assertEqual(clearance(h, s), bounds)
                self.assertEqual(contact_class(bounds), tag)
                corners = tuple(a-b for a, b in product(h, s))
                self.assertEqual((min(corners), max(corners)), bounds)

    def test_offsets_can_both_have_same_sign(self):
        self.assertEqual(limits(100, 1, 3), (101, 103))
        self.assertEqual(limits(100, -3, -1), (97, 99))

    def test_zero_does_not_force_strict_sign(self):
        for bounds in ((0, 2), (-2, 0), (0, 0)):
            self.assertEqual(contact_class(bounds), "zero-boundary")

    def test_same_endpoint_pairing_would_miss_mixed(self):
        h, s, bounds, _ = self.cases[1]
        self.assertEqual(tuple(a-b for a, b in zip(h, s)), (-1, -1))
        self.assertEqual(clearance(h, s), bounds)

    def test_invalid(self):
        with self.assertRaises(ValueError):
            limits(100, 2, 1)
        with self.assertRaises(ValueError):
            clearance((102, 100), (100, 101))


if __name__ == "__main__":
    unittest.main(verbosity=2)
