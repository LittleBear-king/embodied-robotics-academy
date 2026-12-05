from fractions import Fraction as F
from itertools import product
import unittest
from paper_plane import front_delta, tilted_delta


def intersect_by_normal(z, f, a, b, c, u):
    # Plane normal (-b, a) through (0,z); ray points along (u-c, f).
    mult = F(a*z)/(-b*(u-c)+a*f)
    x, depth = mult*(u-c), mult*f
    return a*x+b*(depth-z)


class PaperProjection(unittest.TestCase):
    def test_named_counterexample(self):
        a, b = F(3, 5), F(4, 5)
        self.assertEqual(tilted_delta(4, 10, a, b, 0, 0, 1), F(10, 13))
        self.assertEqual(tilted_delta(4, 10, a, b, 0, 3, 4), F(50, 21))
        self.assertEqual(front_delta(400, 800, 400, 3, 4), (F(3, 2), F(4)))

    def test_independent_ray_geometry(self):
        cases = 0
        for z, f, ab, c, p, r in product(
            (1, 4, 6), (8, 10), ((F(3, 5), F(4, 5)), (F(4, 5), F(-3, 5)), (1, 0)),
            (0, 2), (-1, 0, 1, 2, 3, 4), (-1, 0, 1, 2, 3, 4)
        ):
            a, b = ab
            d = tilted_delta(z, f, a, b, c, p, r)
            expected = intersect_by_normal(z, f, a, b, c, r)-intersect_by_normal(z, f, a, b, c, p)
            self.assertEqual(d, expected)
            self.assertEqual(tilted_delta(z, f, a, b, c, r, p), -d)
            self.assertEqual(tilted_delta(z, 2*f, a, b, 2*c+1, 2*p+1, 2*r+1), d)
            cases += 1
        self.assertEqual(cases, 1296)

    def test_front_reprojection_marker_coordinates(self):
        for z, f, g, x1, y1, x2, y2 in product(
            (1, 4), (2, 5), (2, 5), (-1, 0, 2), (-1, 0, 2), (-1, 0, 2), (-1, 0, 2)
        ):
            du = F(f*x2, z)-F(f*x1, z)
            dv = F(g*y2, z)-F(g*y1, z)
            self.assertEqual(front_delta(z, f, g, du, dv), (x2-x1, y2-y1))

    def test_invalid(self):
        a, b = F(3, 5), F(4, 5)
        for v in (F(15, 2), 8):
            with self.assertRaises(ValueError):
                tilted_delta(4, 10, a, b, 0, 0, v)
        for args in ((0, 2, 3, 1, 1), (4, 0, 3, 1, 1), (4, 2., 3, 1, 1),
                     (4, 2, 3, True, 1)):
            with self.assertRaises(ValueError):
                front_delta(*args)
        with self.assertRaises(ValueError):
            tilted_delta(4, 10, a, 1, 0, 0, 1)
