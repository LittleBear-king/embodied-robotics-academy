from itertools import product
from fractions import Fraction as F
import unittest
from paper_view import assess, ruler_ratio, Result


class PaperOptics(unittest.TestCase):
    def test_paper_counterexamples(self):
        self.assertEqual(assess(8, 4, (0, 8), (-1, 1), 4, 2,
                                (2, F(-1, 4), F(1, 4))),
                         Result((2, 6), True, True, True))
        self.assertFalse(assess(8, 4, (0, 8), (-1, 1), 4, 2, (8, -1, 1)).shadow)
        self.assertFalse(assess(8, 4, (0, 8), (0, 1), 8, 2).span_proxy)
        self.assertTrue(assess(8, 4, (0, 8), (0, 1), 4, 2).span_proxy)

    def test_ray_inverse_oracle(self):
        cases = 0
        for f, axis, z, t, target, blocker in product(
            (1, 4, 8), (0, 3), (1, 2, 4), (1, 2),
            ((-3, -1), (-1, 1), (0, 1), (1, 2)),
            (None, (1, -1, 1), (2, 0, 2), (4, -2, 0))
        ):
            lo, hi = (-3, 3)
            x, y = target
            got = assess(f, axis, (lo, hi), target, z, t, blocker)
            ends = (F(lo-axis)*z/f, F(hi-axis)*z/f)
            self.assertEqual(got.whole_viewport, ends[0] <= x and y <= ends[1])
            expected = False
            if blocker is not None and blocker[0] < z:
                zo, left, right = blocker
                # Compute front ray coordinates at the two target endpoints,
                # not projection on the imaging plane.
                expected = not (F(y*zo, z) < left or F(x*zo, z) > right)
            self.assertEqual(got.shadow, expected)
            self.assertEqual(got.span_proxy, f*(y-x) >= t*z)
            self.assertEqual(got.projection, (axis+F(f*x, z), axis+F(f*y, z)))
            cases += 1
        self.assertEqual(cases, 576)

    def test_edges_and_ruler(self):
        self.assertTrue(assess(8, 4, (0, 8), (-2, 2), 4, 8).whole_viewport)
        self.assertTrue(assess(8, 4, (0, 8), (-1, 1), 4, 2, (2, F(1, 2), 1)).shadow)
        self.assertEqual(ruler_ratio(8, 4), F(1, 2))
        self.assertEqual(ruler_ratio(4, 8), 2)
        self.assertEqual(ruler_ratio(8, 8), 1)

    def test_invalid(self):
        for a in ((0, 4, (0, 8), (-1, 1), 4, 2),
                  (8, 4, (0, 0), (-1, 1), 4, 2),
                  (8, 4, (0, 8), (-1, 1), -4, 2),
                  (8, True, (0, 8), (-1, 1), 4, 2),
                  (8, 4, (0, 8), (-1, 1), 4.0, 2),
                  (8, 4, (0, 8), (-1, 1), 4, 2, (0, -1, 1))):
            with self.assertRaises(ValueError):
                assess(*a)
        with self.assertRaises(ValueError):
            ruler_ratio(0, 1)
