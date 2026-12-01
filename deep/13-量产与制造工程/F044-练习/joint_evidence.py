"""Virtual evidence ledger. Integers are abstract, not process settings."""
import sys
import unittest
from collections import Counter
from dataclasses import dataclass, replace


@dataclass(frozen=True)
class Evidence:
    method: str = "fastener"
    recipe_ok: bool | None = True
    history_ok: bool | None = True
    specimen: str = "B17"
    outcome_specimen: str | None = "B17"
    outcome_eligible: bool | None = True
    shift_index: int | None = 1


def review(e):
    if e.method not in ("fastener", "bond"):
        raise ValueError("unknown virtual method")
    process = {"recipe": e.recipe_ok, "history": e.history_ok}
    confirmed = [k+":failed" for k, v in process.items() if v is False]
    missing = [k+":unknown" for k, v in process.items() if v is None]
    process_state = "fail" if confirmed else "unknown" if missing else "pass"
    outcome_tags = []
    if e.outcome_specimen is None:
        outcome_tags.append("outcome:identity_missing")
    elif e.outcome_specimen != e.specimen:
        outcome_tags.append("outcome:wrong_identity")
    if e.outcome_eligible is not True:
        outcome_tags.append("outcome:qualification_unproven")
    if e.shift_index is None:
        outcome_tags.append("outcome:reading_missing")
    if outcome_tags:
        outcome = "unknown"
    else:
        outcome = "pass" if abs(e.shift_index) <= 2 else "fail"
        if outcome == "fail":
            outcome_tags.append("outcome:retention_failed")
    hold = process_state == "fail" or outcome == "fail" or "outcome:wrong_identity" in outcome_tags
    state = "hold" if hold else "pending" if "unknown" in (process_state,outcome) else "candidate"
    return process_state, outcome, state, tuple(confirmed+missing+outcome_tags)


def fixtures():
    r = Evidence()
    yield "fastener_nominal", r
    yield "fastener_good_recipe_failed_retention", replace(r, shift_index=4)
    yield "fastener_bad_history_observed_pass", replace(r, history_ok=False)
    yield "good_recipe_wrong_result_id", replace(r, outcome_specimen="B71", shift_index=0)
    yield "exact_boundary", replace(r, shift_index=-2)
    yield "bond_nominal", replace(r, method="bond")
    yield "bond_missing_history", replace(r, method="bond", history_ok=None)
    yield "bond_unqualified_observed_fail", replace(r, method="bond", outcome_eligible=False, shift_index=4)
    yield "bond_both_failed", replace(r, method="bond", recipe_ok=False, shift_index=4)
    yield "bond_no_result", replace(r, method="bond", shift_index=None)


class Tests(unittest.TestCase):
    def test_independent_axes(self):
        self.assertEqual(review(Evidence(shift_index=4))[:3],("pass","fail","hold"))
        self.assertEqual(review(Evidence(recipe_ok=False))[:3],("fail","pass","hold"))

    def test_disqualified_reading_not_outcome(self):
        self.assertEqual(review(Evidence(outcome_eligible=False,shift_index=50)),
                         ("pass","unknown","pending",("outcome:qualification_unproven",)))
        self.assertEqual(review(Evidence(outcome_specimen="X",shift_index=0))[:3],
                         ("pass","unknown","hold"))

    def test_inclusive_boundaries(self):
        self.assertEqual([review(Evidence(shift_index=i))[1] for i in (-3,-2,2,3)],
                         ["fail","pass","pass","fail"])

    def test_coincident_causes_preserved(self):
        self.assertEqual(review(Evidence(recipe_ok=False,history_ok=None,shift_index=4))[3],
                         ("recipe:failed","history:unknown","outcome:retention_failed"))

    def test_denominator(self):
        self.assertEqual(Counter(review(e)[2] for _,e in fixtures()),
                         {"candidate":3,"hold":4,"pending":3})


if __name__ == "__main__":
    if sys.argv[1:]==["--test"]:
        unittest.main(argv=[sys.argv[0]],verbosity=2)
    elif not sys.argv[1:]:
        for label,e in fixtures():
            print(label,*review(e))
    else:
        raise SystemExit("usage: joint_evidence.py [--test]")
