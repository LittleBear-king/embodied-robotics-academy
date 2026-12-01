"""Offline vector/virtual-work comparison and fictional card scope; no simulator or device."""
from dataclasses import dataclass, replace
from fractions import Fraction as Q
import sys
import unittest

REV = "paper-assembly-r4"
FRAME = "joint-local"
R = (Q(".018"), Q(".024"))
F = (Q(3), Q(-4))


@dataclass(frozen=True)
class Card:
    stage: str
    revision: str
    frame: str
    torque: Q


SIM = Card("paper-sim", REV, FRAME, Q("-.144"))


def cross(r, f):
    return r[0]*f[1]-r[1]*f[0]


def work_oracle(r, f, q):
    if not 0 < q < 1:
        raise ValueError("invalid rational rotation parameter")
    c, s = (1-q*q)/(1+q*q), 2*q/(1+q*q)

    def work(sine):
        p = (c*r[0]-sine*r[1], sine*r[0]+c*r[1])
        return sum(a*(b-v) for a, b, v in zip(f, p, r))

    return (work(s)-work(-s))/(2*s)


def review(candidate, r=R, f=F):
    if (candidate.revision, candidate.frame) != (REV, FRAME):
        return "PAPER_ONLY_NO_MANUFACTURE", "different-source"
    if candidate.stage != "paper-sim":
        return "PAPER_ONLY_NO_MANUFACTURE", "wrong-evidence-type"
    if candidate.torque != cross(r, f):
        return "PAPER_ONLY_NO_MANUFACTURE", "contradiction"
    return "PAPER_ONLY_NO_MANUFACTURE", "model-agreement-only"


class Tests(unittest.TestCase):
    def test_independent_geometric_work_witness(self):
        self.assertEqual(cross(R, F), Q("-.144"))
        for q in (Q(1, 100), Q(1, 7)):
            self.assertEqual(work_oracle(R, F, q), Q("-.144"))

    def test_direction_and_scale_counterexamples(self):
        for value in (Q(".144"), Q(-144)):
            self.assertEqual(review(replace(SIM, torque=value))[1], "contradiction")

    def test_wrong_scope_not_rescued_by_correct_number(self):
        self.assertEqual(review(replace(SIM, stage="drawing"))[1], "wrong-evidence-type")
        self.assertEqual(review(replace(SIM, frame="world"))[1], "different-source")
        self.assertEqual(review(replace(SIM, revision="paper-r3"))[1], "different-source")

    def test_radial_force_does_not_mean_no_force(self):
        radial = (3*R[0], 3*R[1])
        self.assertEqual(cross(R, radial), 0)
        self.assertEqual(work_oracle(R, radial, Q(1, 10)), 0)
        self.assertNotEqual(radial, (0, 0))

    def test_paper_agreement_never_manufacturing_release(self):
        self.assertEqual(review(SIM),
                         ("PAPER_ONLY_NO_MANUFACTURE", "model-agreement-only"))


if __name__ == "__main__":
    if "--demo" in sys.argv:
        print("cross and virtual work", cross(R, F), work_oracle(R, F, Q(1, 100)))
        print("matching", review(SIM))
        print("bad sign", review(replace(SIM, torque=-SIM.torque)))
    else:
        unittest.main()
