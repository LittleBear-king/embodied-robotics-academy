"""Audit synthetic corner smoothing with exact segment and bounded curve checks."""
from math import hypot
import sys
import unittest


A, B, C = (-2.0, 0.0), (-2.0, 2.0), (0.0, 2.0)
CENTER = (-1.5, 1.5)
R = 0.22


def distance(a, b):
    return hypot(a[0]-b[0], a[1]-b[1])


def curve(t):
    u = 1 - t
    return tuple(u*u*a + 2*u*t*b + t*t*c for a, b, c in zip(A, B, C))


def segment_distance(center, a, b):
    dx, dy = b[0]-a[0], b[1]-a[1]
    norm_sq = dx*dx + dy*dy
    if norm_sq == 0:
        return distance(center, a)
    t = min(1.0, max(0.0, ((center[0]-a[0])*dx + (center[1]-a[1])*dy)/norm_sq))
    return distance(center, (a[0]+t*dx, a[1]+t*dy))


def polyline_margin(points, center=CENTER, radius=R):
    return min(segment_distance(center, a, b) for a, b in zip(points, points[1:]))-radius


def audit_curve(intervals, center=CENTER, radius=R):
    if intervals < 1 or radius < 0:
        raise ValueError("invalid sample interval count or radius")
    points = tuple(curve(k / intervals) for k in range(intervals+1))
    margin = min(distance(p, center) for p in points)-radius
    # B'(t) = (4t, 4(1-t)), whose norm is <= 4 on [0,1].
    bound = margin - 2/intervals
    state = "collision_witness" if margin <= 0 else "certified_clear" if bound > 0 else "unknown"
    return state, margin, bound


def chord_length(points):
    return sum(distance(a,b) for a,b in zip(points, points[1:]))


class Test(unittest.TestCase):
    def test_independent_corner_clear_and_midpoint_collision(self):
        self.assertAlmostEqual(polyline_margin((A,B,C)), 0.5-R)
        self.assertEqual(curve(0.5), CENTER)
        self.assertEqual(audit_curve(2), ("collision_witness", -R, -1-R))

    def test_endpoints_not_proof(self):
        state, margin, _ = audit_curve(1)
        self.assertGreater(margin, 0)
        self.assertEqual(state, "unknown")

    def test_lower_bound_can_certify_separate_case(self):
        # Entire curve x in [-2,0]; center x=1. Even ignoring y, gap >= 1.
        self.assertEqual(audit_curve(8, center=(1,0))[0], "certified_clear")
        sample = (1.0, 1.0)
        self.assertAlmostEqual(segment_distance(sample, A, A), hypot(3,1))

    def test_shorter_chord_estimate_not_safety_and_bad_input(self):
        self.assertEqual(chord_length((A,B,C)), 4)
        self.assertLess(chord_length(tuple(curve(k/32) for k in range(33))), 4)
        with self.assertRaises(ValueError):
            audit_curve(0)


if __name__ == "__main__":
    if sys.argv[1:] == ["--test"]:
        unittest.main(argv=[sys.argv[0]], verbosity=2)
    elif not sys.argv[1:]:
        print("polyline_margin", polyline_margin((A,B,C)))
        print("curve_length_chord_approx", chord_length(tuple(curve(k/32) for k in range(33))))
        for n in (1, 2, 8):
            print(n, audit_curve(n))
        print("separate_control", audit_curve(8, center=(1,0)))
    else:
        raise SystemExit("usage: continuous_audit.py [--test]")
