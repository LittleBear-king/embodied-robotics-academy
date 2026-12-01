"""Synthetic planar review only. No physical, CAD, or actuation interface."""
from dataclasses import dataclass, replace
from fractions import Fraction as Q
import sys
import unittest


@dataclass(frozen=True)
class Pose:
    label: str
    cos: Q
    sin: Q
    frame: str = "local-r1"


@dataclass(frozen=True)
class Contract:
    rev: str = "local-r1"
    arm: Q = Q(30)
    obstacle: tuple[Q, Q] = (Q(18), Q(24))
    sum_radius: Q = Q(7)
    force: Q = Q(10)
    available_nm: Q | None = Q(1, 4)


SPEC = Contract()
POSES = (Pose("start", Q(1), Q(0)),
         Pose("middle", Q(3, 5), Q(4, 5)),
         Pose("end", Q(0), Q(1)))


def check(pose, spec):
    if pose.frame != spec.rev:
        return "PAPER_ONLY", None, ("different-reference",)
    if pose.cos**2+pose.sin**2 != 1:
        raise ValueError("invalid pose sine and cosine")
    x, y = spec.arm*pose.cos, spec.arm*pose.sin
    ox, oy = spec.obstacle
    distance_sq = (x-ox)**2+(y-oy)**2
    demand = abs(x)*spec.force/1000
    reasons = []
    if distance_sq <= spec.sum_radius**2:
        reasons.append("proxy-contact")
    if spec.available_nm is None:
        reasons.append("drive-unknown")
    elif demand > spec.available_nm:
        reasons.append("static-moment")
    return "PAPER_ONLY", (x, y, distance_sq, demand), tuple(reasons)


class Tests(unittest.TestCase):
    def test_endpoints_do_not_cover_continuous_sweep(self):
        rows = [check(p, SPEC) for p in POSES]
        self.assertEqual([r[1][2] for r in rows], [720, 0, 360])
        self.assertEqual([r[2] for r in rows], [("static-moment",), ("proxy-contact",), ()])

    def test_separate_lever_moments(self):
        self.assertEqual([check(p, SPEC)[1][3] for p in POSES], [Q(".30"), Q(".18"), 0])

    def test_missing_capacity_not_implicitly_zero(self):
        self.assertEqual(check(POSES[1], replace(SPEC, available_nm=None))[2],
                         ("proxy-contact", "drive-unknown"))
        self.assertEqual(check(POSES[1], replace(SPEC, available_nm=Q(0)))[2],
                         ("proxy-contact", "static-moment"))

    def test_contact_equality_and_moment_equality_not_same_policy(self):
        spec = replace(SPEC, obstacle=(Q(18), Q(31)), available_nm=Q(".18"))
        self.assertEqual(check(POSES[1], spec)[2], ("proxy-contact",))

    def test_reference_and_pose_validation(self):
        self.assertEqual(check(replace(POSES[0], frame="other"), SPEC),
                         ("PAPER_ONLY", None, ("different-reference",)))
        with self.assertRaises(ValueError):
            check(Pose("bad", Q(1), Q(1)), SPEC)


if __name__ == "__main__":
    if "--demo" in sys.argv:
        for p in POSES:
            print(p.label, check(p, SPEC))
    else:
        unittest.main()
