"""Inert four-direction paper values, not any real inspection workflow."""
from fractions import Fraction as F
import unittest


def components(r):
    if len(r) != 4:
        raise ValueError("expected 0/90/180/270 synthetic row")
    a, b, c, d = map(F, r)
    return ((a+b+c+d)/4, ((a-c)/2, (b-d)/2),
            (a+c-b-d)/4, max(r)-min(r))


def compare(z0, row0, z1, row1):
    if z1 <= z0:
        raise ValueError("distinct increasing stations required")
    p, q = components(row0)[1], components(row1)[1]
    return tuple((b-a)/(z1-z0) for a, b in zip(p, q))


class Tests(unittest.TestCase):
    offset = (12, 10, 8, 10)
    uneven = (12, 8, 12, 8)

    def test_same_range_not_same_mechanism(self):
        a, b = components(self.offset), components(self.uneven)
        self.assertEqual(a, (10, (2, 0), 0, 4))
        self.assertEqual(b, (10, (0, 0), 2, 4))

    def test_parallel_offset_not_no_offset(self):
        self.assertEqual(compare(0, self.offset, 5, self.offset), (0, 0))
        self.assertEqual(components(self.offset)[1], (2, 0))

    def test_station_difference_gives_toy_slope(self):
        self.assertEqual(compare(0, self.offset, 5, (13, 9, 7, 11)), (F(1, 5), F(-1, 5)))

    def test_shape_and_center_can_coexist(self):
        self.assertEqual(components((14, 8, 10, 8)), (10, (2, 0), 2, 6))

    def test_invalid(self):
        with self.assertRaises(ValueError):
            components([1, 2, 3])
        with self.assertRaises(ValueError):
            compare(0, self.offset, 0, self.uneven)


if __name__ == "__main__":
    unittest.main(verbosity=2)
