"""Fictional same-baseline mechanical comparison. No devices, CAD or supplier quotes."""
from dataclasses import dataclass, replace
from fractions import Fraction as Q
import sys
import unittest


@dataclass(frozen=True)
class Scope:
    pose: str
    count: int
    width_mm: Q
    moment_nm: Q
    max_cost: Q


@dataclass(frozen=True)
class Concept:
    pose: str
    interface: str
    setup: Q
    per_unit: Q
    width_mm: Q
    moving_grams: Q
    direct_nm: Q | None = None
    axial_n: Q | None = None
    moment_arm_mm: Q | None = None


SCOPE = Scope("paper-pose", 4, Q(22), Q("1/5"), Q(90))
A = Concept("paper-pose", "axis", Q(20), Q(14), Q(18), Q(36), direct_nm=Q("1/4"))
B = Concept("paper-pose", "link", Q(48), Q(9), Q(24), Q(21),
            axial_n=Q(15), moment_arm_mm=Q(20))


def moment(option):
    if option.interface == "axis":
        return option.direct_nm
    if option.interface == "link":
        return (None if option.axial_n is None or option.moment_arm_mm is None
                else option.axial_n*option.moment_arm_mm/1000)
    raise ValueError("unknown interface")


def evaluate(scope, option):
    if scope.count < 1:
        raise ValueError("nonpositive lot")
    if scope.pose != option.pose:
        return "PAPER_ONLY", None, ("different-pose",)
    avail = moment(option)
    cost = option.setup+scope.count*option.per_unit
    gaps = []
    if option.width_mm > scope.width_mm:
        gaps.append("width")
    if avail is None:
        gaps.append("moment-unknown")
    elif avail < scope.moment_nm:
        gaps.append("moment")
    if cost > scope.max_cost:
        gaps.append("lot-cost")
    return "PAPER_ONLY", (cost, option.width_mm, avail, option.moving_grams), tuple(gaps)


class Tests(unittest.TestCase):
    def test_two_rows_same_budget(self):
        self.assertEqual(evaluate(SCOPE, A),
                         ("PAPER_ONLY", (76, 18, Q("1/4"), 36), ()))
        self.assertEqual(evaluate(SCOPE, B),
                         ("PAPER_ONLY", (84, 24, Q("3/10"), 21), ("width",)))

    def test_cross_over_whole_lot_not_single_piece(self):
        self.assertEqual(evaluate(replace(SCOPE, count=5), A)[1][0], 90)
        self.assertEqual(evaluate(replace(SCOPE, count=5), B)[1][0], 93)
        self.assertLess(evaluate(replace(SCOPE, count=6), B)[1][0],
                        evaluate(replace(SCOPE, count=6), A)[1][0])
        self.assertIn("lot-cost", evaluate(replace(SCOPE, count=6), B)[2])

    def test_lever_shorter_counterexample(self):
        row = evaluate(SCOPE, replace(B, moment_arm_mm=Q(12)))
        self.assertEqual(row[1][2], Q("9/50"))
        self.assertEqual(row[2], ("width", "moment"))

    def test_unknown_moment_and_bad_pose(self):
        self.assertEqual(evaluate(SCOPE, replace(B, moment_arm_mm=None))[2],
                         ("width", "moment-unknown"))
        self.assertEqual(evaluate(SCOPE, replace(A, pose="other"))[2], ("different-pose",))

    def test_width_relaxation_is_new_study(self):
        self.assertEqual(evaluate(replace(SCOPE, width_mm=Q(24)), B)[2], ())
        self.assertEqual(evaluate(SCOPE, B)[2], ("width",))


if __name__ == "__main__":
    if "--demo" in sys.argv:
        for p in (A, B):
            print(p.interface, evaluate(SCOPE, p))
    else:
        unittest.main()
