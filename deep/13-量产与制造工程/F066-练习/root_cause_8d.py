"""Fictional 8D investigation, separate evidence; no actual correction or approval."""
from dataclasses import dataclass, replace
from itertools import product
import sys
import unittest


@dataclass(frozen=True)
class Run:
    shift_b: bool
    warm_lot: bool
    stale_reference: bool
    discrepancy: bool
    evidence_id: str


FACTORS = ("shift_b", "warm_lot", "stale_reference")
INITIAL = (Run(False, False, False, False, "initial-1"),
           Run(True, True, True, True, "initial-2"))
CROSSED = tuple(Run(a, b, c, c, f"crossed-{i}")
                for i, (a, b, c) in enumerate(product((False, True), repeat=3), 1))
HOLDOUT = (Run(True, False, True, True, "independent-A"),
           Run(True, False, False, False, "independent-B"))


def matches(rows):
    return tuple(factor for factor in FACTORS if rows and
                 all(getattr(r, factor) == r.discrepancy for r in rows))


def assess(train, hold):
    fit = matches(train)
    if len(fit) != 1:
        return "training-confounded", fit
    if (not hold or len({r.evidence_id for r in hold}) != len(hold)
            or {r.evidence_id for r in train} & {r.evidence_id for r in hold}):
        return "training-missing-independent-check", fit
    f = fit[0]
    if not {getattr(r, f) for r in hold} == {True, False}:
        return "training-missing-independent-check", fit
    if any(getattr(r, f) != r.discrepancy for r in hold):
        return "training-holdout-contradiction", fit
    return "training-mechanism-supported-not-approved", fit


class Test(unittest.TestCase):
    def test_initial_support_confounds_all_three(self):
        self.assertEqual(matches(INITIAL), FACTORS)
        self.assertEqual(assess(INITIAL, HOLDOUT), ("training-confounded", FACTORS))

    def test_independent_subtraction_and_counterexamples(self):
        self.assertEqual(len(CROSSED), 8)
        self.assertEqual(sum(r.discrepancy for r in CROSSED if r.shift_b), 2)
        self.assertEqual(sum(r.discrepancy for r in CROSSED if r.warm_lot), 2)
        self.assertFalse(next(r.discrepancy for r in CROSSED if r.shift_b and r.warm_lot and not r.stale_reference))
        self.assertEqual(assess(CROSSED, HOLDOUT),
                         ("training-mechanism-supported-not-approved", ("stale_reference",)))

    def test_one_sided_or_reused_evidence_does_not_verify(self):
        self.assertEqual(assess(CROSSED, HOLDOUT[:1])[0], "training-missing-independent-check")
        self.assertEqual(assess(CROSSED, (replace(HOLDOUT[0], evidence_id=CROSSED[0].evidence_id), HOLDOUT[1]))[0],
                         "training-missing-independent-check")

    def test_hypothesis_must_survive_holdout(self):
        broken = (replace(HOLDOUT[0], discrepancy=False), HOLDOUT[1])
        self.assertEqual(assess(CROSSED, broken), ("training-holdout-contradiction", ("stale_reference",)))


if __name__ == "__main__":
    if sys.argv[1:] == ["--test"]:
        unittest.main(argv=[sys.argv[0]], verbosity=2)
    else:
        print("initial", assess(INITIAL, HOLDOUT))
        print("crossed only", assess(CROSSED, ()))
        print("crossed + separate evidence", assess(CROSSED, HOLDOUT))
