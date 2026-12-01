"""Synthetic evidence/support map only; no real diagnostics or device access."""
from dataclasses import dataclass, replace
import sys
import unittest


@dataclass(frozen=True)
class PaperTrace:
    scenario: str
    stimulus: str
    expected_ids: tuple[int, ...]
    received_ids: tuple[int, ...]
    observation_complete: bool
    independent_injector_receipt: bool


@dataclass(frozen=True)
class Report:
    cause_status: str
    mode: str
    missing_ids: tuple[int, ...]
    local_effect: str
    task_effect: str
    conditional_hazard: str
    physical_outcome: str = "unmeasured"


EFFECTS = {
    "preview": ("visual frame absent if used", "display can skip a beat", "no physical path in fixture"),
    "replay": ("required comparison sample absent", "paired verdict not supported", "overclaim if gap ignored"),
    "candidate": ("feedback freshness cannot be established", "paper progress remains on hold",
                  "unexpected motion only if separate actuation assumptions apply"),
}


def assess(t):
    if t.scenario not in EFFECTS or t.stimulus not in ("nominal", "paper-omission"):
        raise ValueError("unknown synthetic contract")
    for seq in (t.expected_ids, t.received_ids):
        if any(type(v) is not int or v < 0 for v in seq) or tuple(sorted(set(seq))) != seq:
            raise ValueError("ordered unique synthetic ids required")
    if not set(t.received_ids) <= set(t.expected_ids):
        raise ValueError("mismatched frame family")
    cause = ("declared-paper-omission" if t.stimulus == "paper-omission"
             and t.independent_injector_receipt else "cause-not-established")
    if not t.observation_complete:
        return Report(cause, "observer-gap", (), "unknown", "unknown", "not assessed")
    absent = tuple(i for i in t.expected_ids if i not in t.received_ids)
    if not absent:
        return Report(cause, "no-absence-observed", (), "not observed", "not observed", "not assessed")
    return Report(cause, "missing-at-observed-boundary", absent, *EFFECTS[t.scenario])


def fixture(scenario):
    return PaperTrace(scenario, "paper-omission", (1, 2, 3), (1, 3), True, True)


class Tests(unittest.TestCase):
    def test_same_mode_different_task_effect(self):
        cases = [assess(fixture(s)) for s in EFFECTS]
        self.assertEqual({c.mode for c in cases}, {"missing-at-observed-boundary"})
        self.assertEqual({c.missing_ids for c in cases}, {(2,)})
        self.assertEqual(len({c.task_effect for c in cases}), 3)
        self.assertEqual({c.physical_outcome for c in cases}, {"unmeasured"})

    def test_observer_gap_not_missing_mode(self):
        r = assess(replace(fixture("candidate"), observation_complete=False))
        self.assertEqual((r.mode, r.missing_ids, r.task_effect), ("observer-gap", (), "unknown"))
        self.assertEqual(r.cause_status, "declared-paper-omission")

    def test_missing_is_not_cause(self):
        r = assess(replace(fixture("replay"), independent_injector_receipt=False))
        self.assertEqual((r.cause_status, r.mode),
                         ("cause-not-established", "missing-at-observed-boundary"))

    def test_nominal_and_unmanifested_fault_are_distinct(self):
        t = replace(fixture("preview"), received_ids=(1, 2, 3))
        self.assertEqual(assess(t).mode, "no-absence-observed")
        self.assertEqual(assess(t).cause_status, "declared-paper-omission")
        self.assertEqual(assess(replace(t, stimulus="nominal")).cause_status,
                         "cause-not-established")

    def test_no_approval_even_with_complete_observation(self):
        self.assertEqual(assess(fixture("candidate")).physical_outcome, "unmeasured")
        self.assertIn("only if", assess(fixture("candidate")).conditional_hazard)

    def test_bad_scope_and_identity(self):
        t = fixture("preview")
        for x in (replace(t, scenario="other"), replace(t, received_ids=(1,1,3)),
                  replace(t, received_ids=(0,)), replace(t, expected_ids=(1,3,2))):
            with self.assertRaises(ValueError):
                assess(x)


if __name__ == "__main__":
    if sys.argv[1:] == ["--test"]:
        unittest.main(argv=[sys.argv[0]], verbosity=2)
    elif not sys.argv[1:]:
        for s in EFFECTS:
            print(s, assess(fixture(s)))
        print("PAPER CASES ONLY; no harm, probability, or deployment assessment.")
    else:
        raise SystemExit("pass no arguments or --test")
