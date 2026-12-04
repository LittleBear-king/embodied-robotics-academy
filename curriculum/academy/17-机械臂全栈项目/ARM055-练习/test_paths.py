import unittest
from math import hypot, sqrt
from fractions import Fraction as F
from path_model import situation, endpoint_interpolation_is_inside_radius


class PaperEvidence(unittest.TestCase):
    def test_named_points(self):
        for s, expected in [(0, (1, 1)), (1, (-1, 1)),
                            (F(1, 2), (0, sqrt(2)))]:
            p, c, d, _ = situation(s)
            for a, b in zip(p, expected):
                self.assertAlmostEqual(a, b)
            self.assertEqual(d, 1 if s == F(1, 2) else 2)
            self.assertEqual(c, (1-2*s, 1))

    def test_exhaustive_parameter_grid(self):
        for n in range(1, 21):
            for k in range(n+1):
                s = F(k, n)
                p, (x, y), d, w = situation(s)
                self.assertAlmostEqual(hypot(*p), hypot(1, 1))
                self.assertEqual(2-d, F(4*k*(n-k), n*n))
                self.assertEqual(d/4+w*d, 1)
                self.assertEqual(endpoint_interpolation_is_inside_radius(s),
                                 0 < k < n)
                m = (x/2+sqrt(w)*y, y/2-sqrt(w)*x)
                z = (x-m[0], y-m[1])
                self.assertAlmostEqual(hypot(*m), 1)
                self.assertAlmostEqual(hypot(*z), 1)
                self.assertGreater(m[0]*z[1]-m[1]*z[0], 0)
                if k in (0, n):
                    self.assertAlmostEqual(m[0], 1 if k == 0 else 0)
                    self.assertAlmostEqual(m[1], 0 if k == 0 else 1)

    def test_geometric_metric_and_symmetry(self):
        p, c, _, _ = situation(F(1, 2))
        self.assertAlmostEqual(p[1]-c[1], sqrt(2)-1)
        for k in range(1, 15):
            a, _, _, _ = situation(F(k, 30))
            b, _, _, _ = situation(F(30-k, 30))
            self.assertAlmostEqual(a[0], -b[0])
            self.assertAlmostEqual(a[1], b[1])
            self.assertGreater(a[1], 1)
            self.assertLess(a[1], p[1])

    def test_reject_invalid_parameter_not_clamp(self):
        for bad in (True, False, -1, 2, F(-1, 100), F(101, 100),
                    .5, float("nan"), None, "1/2"):
            with self.assertRaises(ValueError):
                situation(bad)
