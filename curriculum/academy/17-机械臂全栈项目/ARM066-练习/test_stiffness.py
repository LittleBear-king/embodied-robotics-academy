from fractions import Fraction as F
from itertools import product
import unittest
from paper_stiffness import spring, work


def independent_potential(a, b, c, p):
    # Scalar completed square, no matrix multiply or midpoint integration.
    x, y = p
    a, b, c = map(F, (a, b, c))
    return (a*(x+c*y/a)**2+(b-c*c/a)*y*y)/2


class PaperEnergy(unittest.TestCase):
    def test_frozen_models(self):
        self.assertEqual(spring(((5, 2), (2, 2)), (1, 1)), ((-7, -4), F(11, 2)))
        self.assertEqual(spring(((2, 0), (0, 8)), (1, 0)), ((-2, 0), 1))
        self.assertEqual(spring(((2, 0), (0, 8)), (0, 1)), ((0, -8), 4))
        self.assertEqual(spring(((5, 0), (0, 5)), (1, 0)), ((-5, 0), F(5, 2)))

    def test_independent_potential_route(self):
        pts = ((0, 0), (1, 2), (-1, 1), (F(2, 3), F(-1, 3)))
        runs = 0
        for a, b, c in product((1, 2, 5), (1, 2, 5), (-1, 0, 1, F(1, 2))):
            if a*b <= c*c:
                continue
            k = ((a, c), (c, b))
            for p, q in product(pts, repeat=2):
                expected = independent_potential(a, b, c, q)-independent_potential(a, b, c, p)
                self.assertEqual(work(k, (p, q)), expected)
                self.assertEqual(work(k, (p, (q[0], p[1]), q)), expected)
                self.assertEqual(work(k, (p, (p[0], q[1]), q)), expected)
                self.assertEqual(spring(k, q)[1], independent_potential(a, b, c, q))
                runs += 1
        self.assertEqual(runs, 544)

    def test_nonsymmetric_loop(self):
        k = ((2, 1), (3, 2))
        loop = ((0, 0), (2, 0), (2, 3), (0, 3), (0, 0))
        self.assertEqual(work(k, loop), 12)
        self.assertEqual(work(k, tuple(reversed(loop))), -12)
        with self.assertRaises(ValueError):
            spring(k, (1, 1))

    def test_reject_outside_positive_domain(self):
        for k in (((1, 2), (2, 1)), ((1, 1), (1, 1)), ((0, 0), (0, 1)),
                  ((-2, 0), (0, -4)), ((True, 0), (0, 2)), ((1, 0),)):
            with self.assertRaises(ValueError):
                spring(k, (1, 1))
        with self.assertRaises(ValueError):
            work(((1, 0), (0, 1)), ((0, 0),))
