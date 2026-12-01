"""Toy parallel walls. Check path portability in a specified shape/motion pair."""
from dataclasses import dataclass
from math import atan2, cos, hypot, pi, sin, sqrt
import sys
import unittest


MAP_ID, HALF_WALL, ARC_R = "same-strip", 0.60, 0.70
CIRCLE = (0.36,)
RECT = (0.80, 0.30)


@dataclass(frozen=True)
class Drive:
    name: str
    pivot: bool
    max_curvature: float


DIFF = Drive("toy-pivot", True, 1.5)
CURVE = Drive("toy-curve", False, 1.5)
WIDE = Drive("toy-wide-turn", False, 0.9)


def extent(shape, yaw):
    if len(shape) == 1:
        return shape[0]
    a, b = shape
    return a*abs(sin(yaw))+b*abs(cos(yaw))


def geometry(path, shape):
    if path == "straight":
        required = extent(shape,0)
    elif path == "pivot":
        required = extent(shape,0) if len(shape)==1 else hypot(*shape)
    elif path == "arc":
        if len(shape) != 1 and atan2(*shape) < pi/4:
            raise ValueError("recipe only proves this arc for limited shape ratios")
        required = ARC_R*(1-cos(pi/4))+extent(shape,pi/4)
    else:
        raise ValueError("unexpected synthetic path")
    return HALF_WALL-required


def check(path, shape, drive):
    if shape not in (CIRCLE, RECT):
        raise ValueError("unrecognized teaching shape")
    margin = geometry(path,shape)
    reasons = []
    if margin <= 0:
        reasons.append("shape_swept_collision")
    if path == "pivot" and not drive.pivot:
        reasons.append("pivot_not_in_motion_model")
    if path == "arc" and 1/ARC_R > drive.max_curvature:
        reasons.append("curvature_not_in_motion_model")
    return MAP_ID, path, drive.name, margin, tuple(reasons)


class Test(unittest.TestCase):
    def test_straight_fits_both_but_does_not_prove_turns(self):
        self.assertAlmostEqual(check("straight",CIRCLE,DIFF)[3],.24)
        self.assertAlmostEqual(check("straight",RECT,DIFF)[3],.30)
        self.assertEqual(check("pivot",CIRCLE,DIFF)[4],())
        self.assertEqual(check("pivot",RECT,DIFF)[4],("shape_swept_collision",))
        self.assertAlmostEqual(check("pivot",RECT,DIFF)[3], .60-sqrt(.73))

    def test_same_shape_different_turn_rules(self):
        self.assertEqual(check("pivot",CIRCLE,CURVE)[4],("pivot_not_in_motion_model",))
        self.assertEqual(check("arc",CIRCLE,CURVE)[4],())
        self.assertEqual(check("arc",CIRCLE,WIDE)[4],("curvature_not_in_motion_model",))

    def test_same_arc_different_shape_and_both_reasons_possible(self):
        row = check("arc",RECT,WIDE)
        self.assertEqual(row[4],("shape_swept_collision","curvature_not_in_motion_model"))
        self.assertAlmostEqual(row[3], 0.60 - 0.70*(1-sqrt(2)/2) - 1.10*sqrt(2)/2)
        self.assertEqual(check("arc",CIRCLE,DIFF)[0], row[0])

    def test_unknown_shape_or_path_not_supported(self):
        with self.assertRaises(ValueError):
            check("straight",(1,2,3),DIFF)
        with self.assertRaises(ValueError):
            check("curve-other",RECT,CURVE)


if __name__ == "__main__":
    if sys.argv[1:] == ["--test"]:
        unittest.main(argv=[sys.argv[0]], verbosity=2)
    elif not sys.argv[1:]:
        for path in ("straight","pivot","arc"):
            for label, shape in (("circle", CIRCLE), ("rectangle",RECT)):
                for drive in (DIFF,CURVE,WIDE):
                    rev, name, drivetrain, margin, why = check(path,shape,drive)
                    print(rev, name, label, drivetrain, round(margin,6), why)
    else:
        raise SystemExit("usage: transfer_check.py [--test]")
