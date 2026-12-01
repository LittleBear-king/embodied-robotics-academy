"""Continuous toy primitives with hand-checkable strip and grid policies."""
from dataclasses import dataclass
from math import cos, floor, isfinite, pi, sin, sqrt
import sys
import unittest


RADIUS = 0.08


@dataclass(frozen=True)
class Pose:
    x: float
    y: float
    yaw: float


def primitive(kind, samples=9):
    if samples < 2 or kind not in {"forward", "left"}:
        raise ValueError("unknown primitive or insufficient samples")
    for k in range(samples):
        t = k / (samples - 1)
        if kind == "forward":
            yield Pose(t, 0.0, 0.0)
        else:
            yaw = t * pi / 4
            yield Pose(sin(yaw), 1 - cos(yaw), yaw)


def key(p, step, bins):
    if not isfinite(step) or step <= 0 or bins < 1:
        raise ValueError("invalid discretization")
    width = 2 * pi / bins
    return floor(p.x / step), floor(p.y / step), floor((p.yaw % (2*pi)) / width + 0.5) % bins


def ceiling_required(poses, step=None, policy="exact"):
    if policy == "exact":
        return max(p.y + RADIUS for p in poses)
    if policy not in {"center", "upper_cell"}:
        raise ValueError("invalid modeled clearance policy")
    shift = 0.5 if policy == "center" else 1.0
    return max((key(p, step, 4)[1] + shift) * step + RADIUS for p in poses)


class Test(unittest.TestCase):
    def test_independent_primitive_endpoints(self):
        straight, left = tuple(primitive("forward")), tuple(primitive("left"))
        self.assertEqual(straight[0], Pose(0.0, 0.0, 0.0))
        self.assertEqual(straight[-1], Pose(1.0, 0.0, 0.0))
        self.assertAlmostEqual(left[-1].x, sqrt(2)/2)
        self.assertAlmostEqual(left[-1].y, 1-sqrt(2)/2)
        self.assertAlmostEqual(left[-1].yaw, pi/4)
        self.assertTrue(all(a.y <= b.y for a,b in zip(left,left[1:])))

    def test_false_pass_and_false_reject_follow_independent_bound(self):
        left = tuple(primitive("left"))
        real = ceiling_required(left)
        self.assertAlmostEqual(real, 1-sqrt(2)/2+RADIUS)
        self.assertFalse(real <= 0.35)
        self.assertTrue(ceiling_required(left, 0.4, "center") <= 0.35)
        self.assertTrue(real <= 0.39)
        self.assertFalse(ceiling_required(left, 0.4, "upper_cell") <= 0.39)
        for ceiling, expected in ((0.35, False), (0.39, True)):
            for policy in ("center", "upper_cell"):
                self.assertEqual(ceiling_required(left, 0.02, policy) <= ceiling, expected)

    def test_aliased_continuous_poses_and_wrapped_key(self):
        close = Pose(0.01, 0.02, pi/16)
        self.assertEqual(key(close, 0.4, 4), key(Pose(0, 0, 0), 0.4, 4))
        self.assertNotEqual(key(close, 0.01, 4), key(Pose(0, 0, 0), 0.01, 4))
        self.assertEqual(key(Pose(0,0,-pi/32), 0.4, 8), key(Pose(0,0,2*pi-pi/32), 0.4, 8))
        self.assertNotEqual(key(Pose(0,0,pi/4), 0.4, 8)[2], 0)

    def test_straight_independent_and_bad_parameters(self):
        self.assertAlmostEqual(ceiling_required(tuple(primitive("forward"))), 0.08)
        with self.assertRaises(ValueError):
            tuple(primitive("left", 1))
        with self.assertRaises(ValueError):
            key(Pose(0,0,0), 0, 4)


if __name__ == "__main__":
    if sys.argv[1:] == ["--test"]:
        unittest.main(argv=[sys.argv[0]], verbosity=2)
    elif not sys.argv[1:]:
        for kind in ("forward", "left"):
            poses = tuple(primitive(kind))
            for policy, step in (("exact", None), ("center", 0.4), ("upper_cell", 0.4),
                                 ("center", 0.02), ("upper_cell", 0.02)):
                bound = ceiling_required(poses, step, policy)
                print(kind, policy, step, round(bound, 6), bound <= 0.35, bound <= 0.39)
    else:
        raise SystemExit("usage: primitive_resolution.py [--test]")
