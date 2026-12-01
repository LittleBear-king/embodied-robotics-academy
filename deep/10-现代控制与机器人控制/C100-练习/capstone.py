"""Offline capstone for a fictional scalar plant. No device or release path."""
from dataclasses import dataclass, replace
from fractions import Fraction as Q
import sys
import unittest

A, OLD, NEW, RATIO = Q("9/10"), Q("1/4"), Q("1/2"), Q("4/5")
HORIZON = 4
ARTIFACT = "paper-capstone-r1"
STAMP = "world-epoch-1"


@dataclass(frozen=True)
class Case:
    key: str
    artifact: str
    frame_epoch: str
    evaluation: int
    plan_arrival: int
    support: Q | None


HIGH = Case("ample", ARTIFACT, STAMP, 8, 7, Q(1))
LOW = replace(HIGH, key="narrow", support=Q("1/10"))


def state_series(gain, cap, x=Q(1)):
    out = []
    for _ in range(HORIZON):
        u = max(-cap, min(cap, -gain*x))
        x = A*x+u
        out.append((u, x))
    return tuple(out)


def report(item):
    if (item.artifact, item.frame_epoch) != (ARTIFACT, STAMP):
        return ("PAPER_ONLY", "identity", None)
    if item.plan_arrival > item.evaluation:
        return ("PAPER_ONLY", "late-plan", None)
    if item.support is None:
        return ("PAPER_ONLY", "unknown-limit", None)
    if item.support < 0:
        raise ValueError("negative magnitude limit")
    paths = tuple(state_series(k, item.support) for k in (OLD, NEW))
    score = tuple(sum(x*x for _, x in p) for p in paths)
    status = "meets-finite-criterion" if score[1] <= RATIO*score[0] else "counterexample"
    return "PAPER_ONLY", status, (paths, score)


class Tests(unittest.TestCase):
    def test_geometric_oracle_high_bound(self):
        _, status, (_, score) = report(HIGH)
        self.assertEqual(status, "meets-finite-criterion")
        self.assertEqual(score, tuple(sum((A-k)**(2*j) for j in range(1, 5))
                                      for k in (OLD, NEW)))

    def test_strict_improvement_fails_at_small_bound(self):
        _, status, (paths, score) = report(LOW)
        self.assertEqual(status, "counterexample")
        self.assertEqual(paths[0], paths[1])
        self.assertEqual(tuple(x for _, x in paths[0]),
                         (Q(".8"), Q(".62"), Q(".458"), Q(".3122")))
        self.assertGreater(score[0], 0)

    def test_evidence_gates_do_not_precompute_outputs(self):
        for item, label in (
            (replace(HIGH, plan_arrival=9), "late-plan"),
            (replace(HIGH, frame_epoch="world-epoch-2"), "identity"),
            (replace(HIGH, artifact="paper-new-record"), "identity"),
            (replace(HIGH, support=None), "unknown-limit"),
        ):
            self.assertEqual(report(item), ("PAPER_ONLY", label, None))

    def test_original_bound_and_contraction_across_synthetic_inputs(self):
        for cap in (Q(0), Q("1/10"), Q(1)):
            for initial in (Q(-2), Q(0), Q(3)):
                for gain in (OLD, NEW):
                    last = initial
                    for u, x in state_series(gain, cap, initial):
                        self.assertLessEqual(abs(u), cap)
                        self.assertLessEqual(abs(x), A*abs(last))
                        self.assertGreaterEqual(x*last, 0)
                        last = x

    def test_zero_limit_known_is_not_missing_and_no_release(self):
        row = report(replace(HIGH, support=Q(0)))
        self.assertEqual(row[:2], ("PAPER_ONLY", "counterexample"))
        self.assertIsNotNone(row[2])


if __name__ == "__main__":
    if "--demo" in sys.argv:
        for item in (HIGH, LOW, replace(HIGH, key="late", plan_arrival=9),
                     replace(HIGH, key="unknown", support=None)):
            scope, status, detail = report(item)
            print(item.key, scope, status, None if detail is None else detail[1])
    else:
        unittest.main()
