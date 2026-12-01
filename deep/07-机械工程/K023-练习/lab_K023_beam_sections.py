#!/usr/bin/env python3
"""Exact rational, offline checks for the synthetic K023 beam examples."""
from fractions import Fraction as F
import unittest

L = 60
A = 30
P = 12
Q = F(1, 5)
C = 120


def span(x):
    if not 0 <= x <= L:
        raise ValueError("coordinate outside beam")
    return F(x)


def rectangle(b, h):
    if b <= 0 or h <= 0:
        raise ValueError("positive section dimensions required")
    return b * h, F(b * h**3, 12), F(b * h**2, 6)


def rect_midpoint_sum(b, h, n):
    dz = F(h, n)
    return sum(b*dz*((i+F(1, 2))*dz-F(h, 2))**2 for i in range(n))


def cantilever_tip_right(x):
    # Right-side free body includes the downward end force for x less than L.
    x = span(x)
    return P, -P*(L-x)


def centered_reactions(moment=0):
    right = F(P*A-moment, L)
    return P-right, right


def simply_supported_left(x, side="right", moment=0):
    x = span(x)
    if side not in ("left", "right"):
        raise ValueError("side must define the point discontinuity")
    left, _ = centered_reactions(moment)
    active = x > A or (x == A and side == "right")
    return left-P*active, left*x-(P*(x-A)+moment)*active


def cantilever_uniform(x):
    x = span(x)
    return Q*(L-x), -Q*(L-x)**2/2


class BeamChecks(unittest.TestCase):
    def test_rectangle_axes_area_and_stress(self):
        b, h = 8, 4
        flat = rectangle(b, h)
        tall = rectangle(h, b)
        self.assertEqual(flat, (32, F(128, 3), F(64, 3)))
        self.assertEqual(tall, (32, F(512, 3), F(128, 3)))
        self.assertEqual(tall[1]/flat[1], 4)
        self.assertEqual(tall[2]/flat[2], 2)
        root_magnitude = abs(cantilever_tip_right(0)[1])
        self.assertEqual(root_magnitude/flat[2], F(135, 4))
        self.assertEqual(root_magnitude/tall[2], F(135, 8))
        with self.assertRaises(ValueError):
            rectangle(0,h)

    def test_area_integral_reconstructed_from_strips(self):
        _, analytical, _ = rectangle(8, 4)
        for n in (2, 4, 8, 32):
            numeric = rect_midpoint_sum(8, 4, n)
            self.assertEqual((analytical - numeric) / analytical, F(1, n*n))

    def test_cantilever_boundary_and_left_free_body(self):
        self.assertEqual(cantilever_tip_right(0), (12, -720))
        self.assertEqual(cantilever_tip_right(L), (12, 0))  # inner limit
        for x in range(0,L,10):
            self.assertEqual(cantilever_tip_right(x)[1], P*x - P*L)
        with self.assertRaises(ValueError):
            cantilever_tip_right(61)

    def test_point_force_shear_jump_moment_continuity(self):
        self.assertEqual(centered_reactions(), (6, 6))
        self.assertEqual(simply_supported_left(A, "left"), (6, 180))
        self.assertEqual(simply_supported_left(A, "right"), (-6, 180))
        self.assertEqual(simply_supported_left(L, "left"), (-6, 0))

    def test_concentrated_couple_changes_moment_not_shear_jump(self):
        self.assertEqual(centered_reactions(C), (8, 4))
        self.assertEqual(simply_supported_left(A,"left",C), (8, 240))
        self.assertEqual(simply_supported_left(A,"right",C), (-4, 120))
        self.assertEqual(simply_supported_left(L,"left",C), (-4,0))
        # Right free body verifies the positive inward bending on the open right span.
        for x in (31, 40, 59):
            self.assertEqual(simply_supported_left(x,moment=C)[1], 4*(L-x))

    def test_uniform_load_root_equivalence_is_not_internal_equivalence(self):
        self.assertEqual(Q*L, P)
        self.assertEqual(cantilever_uniform(0), (12, -360))
        self.assertEqual(cantilever_uniform(30), (6, -90))
        self.assertEqual(cantilever_uniform(60), (0,0))
        for x in range(L):
            m0 = cantilever_uniform(x)[1]
            v0, m1 = cantilever_uniform(x+1)
            v1 = cantilever_uniform(x)[0]
            self.assertEqual(m1-m0, F(v0+v1,2))
        # Equal root force and moment if replacing full distribution by its resultant at x=30.
        # At x=30 on the unloaded right of the concentrated force the result is not equal.
        self.assertEqual(cantilever_uniform(0)[1], -P*A)
        self.assertNotEqual(cantilever_uniform(A)[1], 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
