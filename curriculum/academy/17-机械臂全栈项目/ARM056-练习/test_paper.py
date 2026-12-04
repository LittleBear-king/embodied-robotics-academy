from fractions import Fraction as F
from itertools import product
import unittest
from collision_paper import segment


class Geometry(unittest.TestCase):
    def test_endpoints_and_mid_can_miss(self):
        a, b, o, r = (-2, 0), (2, 0), (F(1, 2), 0), F(1, 8)
        hit = segment(a, b, o, r)
        self.assertEqual(hit.minimum_parameter, F(5, 8))
        self.assertTrue(hit.contact)
        for p in (a, (0, 0), b):
            self.assertFalse(segment(p, p, o, r).contact)

    def test_boundary_and_outside(self):
        args = (-2, 0), (2, 0)
        self.assertTrue(segment(*args, (0, F(1, 2)), F(1, 2)).contact)
        self.assertFalse(segment(*args, (0, F(1, 2)), F(49, 100)).contact)
        self.assertEqual(segment(*args, (3, 0), F(1, 2)).minimum_parameter, 1)
        self.assertEqual(segment(*args, (-3, 0), F(1, 2)).minimum_parameter, 0)
        self.assertTrue(segment((0, 0), (0, 0), (0, 0), 0).contact)
        self.assertFalse(segment((0, 0), (0, 0), (1, 0), 0).contact)

    def test_area_or_obtuse_angle_independent_oracle(self):
        grid = list(product(range(-1, 2), repeat=2))
        for a, b, o in product(grid, repeat=3):
            ux, uy = o[0]-a[0], o[1]-a[1]
            vx, vy = o[0]-b[0], o[1]-b[1]
            dx, dy = b[0]-a[0], b[1]-a[1]
            # Endpoint angles, then perpendicular height via unsigned area.
            if ux*dx+uy*dy <= 0:
                expected = F(ux*ux+uy*uy)
            elif vx*dx+vy*dy >= 0:
                expected = F(vx*vx+vy*vy)
            else:
                expected = F((ux*vy-uy*vx)**2, dx*dx+dy*dy)
            for r in (F(0), F(1, 2), F(1)):
                got = segment(a, b, o, r)
                self.assertEqual(got.distance_squared, expected)
                self.assertEqual(got.contact, expected <= r*r)
                reverse = segment(b, a, o, r)
                self.assertEqual(reverse.distance_squared, expected)
                if a != b:
                    self.assertEqual(got.minimum_parameter + reverse.minimum_parameter, 1)

    def test_invalid(self):
        for r in (-1, True, None, .25, '1/4'):
            with self.assertRaises(ValueError):
                segment((0, 0), (1, 0), (0, 0), r)
        for p in ((0,), (0, 0, 0), (0, False), None):
            with self.assertRaises(ValueError):
                segment((0, 0), (1, 0), p, 0)
