from itertools import permutations, product
from fractions import Fraction as F
import unittest
from paper_wrist import gravity, relocate, residual

I = ((1, 0, 0), (0, 1, 0), (0, 0, 1))
X = ((1, 0, 0), (0, -1, 0), (0, 0, -1))
BIAS = (1, -2, 3, 0, 1, -1)


def columns_to_local(rotation, v):
    return tuple(sum(row[j]*value for row, value in zip(rotation, v)) for j in range(3))


class WristPaper(unittest.TestCase):
    def test_frozen_counterexample(self):
        a = gravity(I, 2, (1, 0, 0))
        b = gravity(X, 2, (1, 0, 0))
        self.assertEqual(a, (0, 0, -10, 0, 10, 0))
        self.assertEqual(b, (0, 0, 10, 0, -10, 0))
        raw = tuple(i+j for i, j in zip(BIAS, b))
        self.assertEqual(residual(raw, BIAS, a), (0, 0, 20, 0, -20, 0))
        self.assertEqual(residual(raw, BIAS, b), (0,)*6)

    def test_independent_base_frame(self):
        count = 0
        for pos, signs in product(permutations(range(3)), product((-1, 1), repeat=3)):
            swaps = sum(pos[i] > pos[j] for i in range(3) for j in range(i+1, 3))
            if (-1)**swaps*signs[0]*signs[1]*signs[2] != 1:
                continue
            r = tuple(tuple(signs[i] if j == pos[i] else 0 for j in range(3)) for i in range(3))
            for p, mass, g, d in product(((0, 0, 0), (1, 2, -1), (F(1, 3), 0, 2)),
                                         (0, 2, F(1, 2)), (1, 5),
                                         ((0, 0, 0), (0, F(1, 2), -2))):
                # Translate point before any torque calculation. Gravity in base
                # has only one component, so no call to the local cross product.
                displaced = tuple(x-y for x, y in zip(p, d))
                xb, yb, _ = tuple(sum(a*b for a, b in zip(row, displaced)) for row in r)
                tau_b = (-mass*g*yb, mass*g*xb, 0)
                expected = columns_to_local(r, (0, 0, -mass*g)) + columns_to_local(r, tau_b)
                got = relocate(gravity(r, mass, p, g), d)
                self.assertEqual(got, expected)
                count += 1
        self.assertEqual(count, 864)

    def test_known_extra_load_and_non_cardinal_rotation(self):
        r = ((F(3, 5), -F(4, 5), 0), (F(4, 5), F(3, 5), 0), (0, 0, 1))
        w = gravity(r, 2, (1, 0, 0))
        self.assertEqual(w, gravity(I, 2, (1, 0, 0)))
        extra = (2, 1, -1, 3, -4, 0)
        raw = tuple(x+y+z for x, y, z in zip(w, BIAS, extra))
        self.assertEqual(residual(raw, BIAS, w), extra)

    def test_domain(self):
        for r in (((1, 0, 0), (0, 1, 0), (0, 0, -1)),
                  ((1, 0, 0), (1, 1, 0), (0, 0, 1)), I[:2]):
            with self.assertRaises(ValueError):
                gravity(r, 2, (1, 0, 0))
        for m in (-1, True, 1.0):
            with self.assertRaises(ValueError):
                gravity(I, m, (1, 0, 0))
        with self.assertRaises(ValueError):
            relocate((1, 0, 0), (0, 0, 1))
