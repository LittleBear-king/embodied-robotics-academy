"""Deliberately synthetic gate review. Never grants operational authorization."""
from dataclasses import dataclass, replace
from fractions import Fraction
import sys
import unittest


@dataclass(frozen=True)
class Bundle:
    representative: bool | None
    total: int
    first_pass: int
    recovered: int
    independent_confirmation: bool | None
    possible_scope: frozenset[str]
    enclosed: frozenset[str]
    boundary_verified: bool | None
    recheck_complete: bool | None
    current_ramp_supported: bool | None


def review(b):
    if b.total < 1 or min(b.first_pass, b.recovered) < 0 or b.first_pass + b.recovered > b.total:
        raise ValueError("invalid accounting")
    if not b.possible_scope:
        raise ValueError("synthetic scope may not be empty")
    conflicts, unknowns = [], []

    def record(value, name):
        if value is False:
            conflicts.append(name)
        elif value is None:
            unknowns.append(name)
        elif value is not True:
            raise ValueError("evidence flags must be bool or None")

    fp = Fraction(b.first_pass, b.total)
    fp_final = Fraction(b.first_pass + b.recovered, b.total)
    record(b.representative, "representative windows")
    record(fp >= Fraction(9, 10), "first pass minimum")
    record(b.possible_scope <= b.enclosed, "uncovered candidate scope")
    record(b.boundary_verified, "scope boundary")
    record(b.independent_confirmation, "independent improvement check")
    record(b.recheck_complete, "recovered-item recheck")
    record(b.current_ramp_supported, "current ramp window")
    if conflicts:
        status = "conflict_in_review"
    elif unknowns:
        status = "incomplete_review"
    else:
        status = "exercise_evidence_complete_only"
    return status, fp, fp_final, tuple(conflicts), tuple(unknowns)


BASE = Bundle(True, 20, 17, 2, None, frozenset({"a", "b", "c"}), frozenset({"a", "b"}),
              None, True, True)
BETTER = replace(BASE, first_pass=18, enclosed=BASE.possible_scope, boundary_verified=True)
COMPLETE = replace(BETTER, independent_confirmation=True)


class Test(unittest.TestCase):
    def test_first_and_final_do_not_share_numerator(self):
        state, first, final, bad, unknown = review(BASE)
        self.assertEqual((first, final), (Fraction(17, 20), Fraction(19, 20)))
        self.assertEqual(state, "conflict_in_review")
        self.assertEqual(bad, ("first pass minimum", "uncovered candidate scope"))
        self.assertEqual(unknown, ("scope boundary", "independent improvement check"))

    def test_evidence_progress_is_not_authorization(self):
        self.assertEqual(review(BETTER), (
            "incomplete_review", Fraction(9, 10), Fraction(1),
            (), ("independent improvement check",)))
        self.assertEqual(review(COMPLETE)[0], "exercise_evidence_complete_only")

    def test_enclosing_known_labels_does_not_validate_boundary(self):
        sample = replace(COMPLETE, boundary_verified=None)
        self.assertEqual(review(sample)[4], ("scope boundary",))
        sample = replace(sample, representative=False)
        self.assertEqual(review(sample)[0], "conflict_in_review")
        self.assertEqual(review(sample)[4], ("scope boundary",))

    def test_no_double_counting_or_empty_scope(self):
        for case in (replace(BASE, total=0), replace(BASE, recovered=4),
                     replace(BASE, possible_scope=frozenset())):
            with self.subTest(case=case), self.assertRaises(ValueError):
                review(case)


if __name__ == "__main__":
    if sys.argv[1:] == ["--test"]:
        unittest.main(argv=[sys.argv[0]], verbosity=2)
    elif not sys.argv[1:]:
        for name, sample in (("raw", BASE), ("new-window", BETTER), ("synthetic-reference", COMPLETE)):
            status, first, final, conflicts, unknowns = review(sample)
            print(name, status, str(first), str(final), conflicts, unknowns)
    else:
        raise SystemExit("usage: gate_defense.py [--test]")
