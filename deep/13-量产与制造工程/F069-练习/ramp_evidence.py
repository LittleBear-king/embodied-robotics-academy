"""Fictional ramp gates; only compares paper evidence, no production scheduling."""
from dataclasses import dataclass, replace
from fractions import Fraction as Q
import sys
import unittest


@dataclass(frozen=True)
class Gate:
    label: str
    yield_floor: Q
    throughput_floor: Q
    supply_floor: int
    windows: int


@dataclass(frozen=True)
class Evidence:
    name: str
    total: int
    good: int
    minutes: int
    eligible_supply: int | None


GATES = (
    Gate("learning", Q(9,10), Q(4,5), 20, 1),
    Gate("repeatability", Q(19,20), Q(1), 40, 2),
    Gate("stress-readiness", Q(49,50), Q(6,5), 60, 2),
)
ROWS = (
    (Evidence("offline-A", 20, 18, 20, 22),),
    (Evidence("offline-B", 40, 38, 38, 45), Evidence("offline-C", 40, 38, 40, None)),
    (),
)


def evaluate(gate, rows):
    missing, conflicts = [], []
    if len(rows) < gate.windows:
        missing.append(("stage", "too-few-windows"))
    if len({r.name for r in rows}) != len(rows):
        conflicts.append(("stage", "duplicate-window"))
    for r in rows:
        if r.minutes <= 0 or r.total <= 0 or not 0 <= r.good <= r.total:
            conflicts.append((r.name, "invalid-count-or-time"))
            continue
        if Q(r.good, r.total) < gate.yield_floor:
            conflicts.append((r.name, "quality"))
        if Q(r.good, r.minutes) < gate.throughput_floor:
            conflicts.append((r.name, "throughput"))
        if r.eligible_supply is None:
            missing.append((r.name, "supply-unverified"))
        elif r.eligible_supply < gate.supply_floor:
            conflicts.append((r.name, "supply"))
    state = ("training-hold-conflict" if conflicts else "training-hold-pending" if missing
             else "training-gate-evidence-complete-not-authorized")
    return state, tuple(conflicts), tuple(missing)


def review(all_rows=ROWS):
    if len(all_rows) != len(GATES):
        raise ValueError("each frozen stage needs an explicit packet")
    result = []
    previous_complete = True
    for gate, rows in zip(GATES, all_rows):
        state, conflicts, missing = evaluate(gate, rows)
        if not previous_complete:
            state = "training-not-reached"
        result.append((gate.label, state, conflicts, missing))
        previous_complete = state == "training-gate-evidence-complete-not-authorized"
    return tuple(result)


class Test(unittest.TestCase):
    def test_three_stage_base_report(self):
        self.assertEqual(review(), (
            ("learning", "training-gate-evidence-complete-not-authorized", (), ()),
            ("repeatability", "training-hold-conflict", (("offline-C", "throughput"),),
             (("offline-C", "supply-unverified"),)),
            ("stress-readiness", "training-not-reached", (), (("stage", "too-few-windows"),)),
        ))

    def test_repair_measured_condition_not_permissions(self):
        rows = (ROWS[0], (ROWS[1][0], replace(ROWS[1][1], minutes=38, eligible_supply=40)), ())
        self.assertEqual(review(rows)[1][1], "training-gate-evidence-complete-not-authorized")
        self.assertEqual(review(rows)[2][1], "training-hold-pending")

    def test_one_bad_window_not_averaged_out_and_supply_is_hard(self):
        extra = Evidence("late", 50, 50, 25, 39)
        state, conflicts, _ = evaluate(GATES[1], ROWS[1]+(extra,))
        self.assertEqual(state, "training-hold-conflict")
        self.assertIn(("offline-C", "throughput"), conflicts)
        self.assertIn(("late", "supply"), conflicts)

    def test_no_duplicates_or_invalid_denominators(self):
        state, conflicts, _ = evaluate(GATES[1], (ROWS[1][0], replace(ROWS[1][0], minutes=0)))
        self.assertEqual(state, "training-hold-conflict")
        self.assertEqual(conflicts, (("stage", "duplicate-window"), ("offline-B", "invalid-count-or-time")))


if __name__ == "__main__":
    if sys.argv[1:] == ["--test"]:
        unittest.main(argv=[sys.argv[0]], verbosity=2)
    else:
        for item in review():
            print(item)
