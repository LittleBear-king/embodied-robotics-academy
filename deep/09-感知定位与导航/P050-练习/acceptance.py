"""Synthetic replay only; ticks, increments and limits are educational."""
import sys
import unittest
from collections import Counter
from dataclasses import dataclass, replace

STEPS = 8
TRUTH = (0, 1, 3, 4, 6, 7, 9, 10, 12)
CASES = ("clean", "drop", "slip", "future", "weak", "collision")


@dataclass(frozen=True)
class Packet:
    stamp: int
    delta: float


def records(case):
    if case not in CASES:
        raise ValueError(case)
    # Literals intentionally independent of TRUTH, the evaluation reference.
    inc = (1, 2, 1, 2, 1, 2, 1, 2)
    for k, u in enumerate(inc, 1):
        wheel, other = Packet(k, u), Packet(k, u)
        geometry_ok = True
        if k == 4:
            if case in ("drop", "collision"):
                wheel = None
            if case == "slip":
                wheel = replace(wheel, delta=u + 4)
            if case == "future":
                wheel = replace(wheel, stamp=k + 1)
            if case == "collision":
                other = replace(other, stamp=k + 1)
            if case in ("weak", "collision"):
                geometry_ok = False
        yield k, wheel, other, geometry_ok


def gate(packet, tick):
    if packet is None:
        return "missing"
    age = tick - packet.stamp  # age, not propagation dt
    if age < 0:
        return "future"
    if age > 0:
        return "stale"
    return "usable"


def replay(case, guarded):
    pos = 0.
    ledger = []
    statuses = Counter()
    for tick, wheel, other, geometry_ok in records(case):
        w, o = gate(wheel, tick), gate(other, tick)
        reasons = {f"wheel:{w}", f"other:{o}"}
        use_w = w == "usable" if guarded else wheel is not None
        use_o = (o == "usable" and geometry_ok) if guarded else other is not None
        if not geometry_ok:
            reasons.add("other:weak")
        if use_w and use_o and abs(wheel.delta - other.delta) > 1.:
            reasons.add("conflict")
            if guarded:
                # Closed-world assumption: 'other' is trusted here only when
                # time matched and the fixture says geometry is informative.
                use_w = False
        sources = [p.delta for p, use in ((wheel, use_w), (other, use_o)) if use]
        if sources:
            pos += sum(sources) / len(sources)
            status = "normal" if len(sources) == 2 else "degraded"
            verdict = pos
        else:
            # No fabricated increment; missing interval is never repaired by
            # merely receiving valid future increments.
            status, verdict = "unavailable", None
        if ledger and ledger[-1][2] == "unavailable":
            status, verdict = "unavailable", None
            reasons.add("history_gap")
        statuses[status] += 1
        ledger.append((tick, verdict, status, frozenset(reasons)))
    errs = [abs(x - TRUTH[k]) for k, x, _, _ in ledger if x is not None]
    return ledger, statuses, len(errs), max(errs, default=None)


class Test(unittest.TestCase):
    def test_clean_exact(self):
        for guarded in (False, True):
            rows, states, n, err = replay("clean", guarded)
            self.assertEqual([x[1] for x in rows], list(TRUTH[1:]))
            self.assertEqual((states["normal"], n, err), (8, 8, 0))

    def test_drop_not_zero(self):
        for guarded in (False, True):
            rows, _, n, err = replay("drop", guarded)
            self.assertEqual((rows[3][1], n, err), (6, 8, 0))
            self.assertIn("wheel:missing", rows[3][3])

    def test_slip_baseline_and_guarded(self):
        self.assertEqual(replay("slip", False)[3], 2)
        rows, counts, _, err = replay("slip", True)
        self.assertEqual((err, counts["degraded"]), (0, 1))
        self.assertIn("conflict", rows[3][3])

    def test_time_sign_and_stale(self):
        self.assertEqual(gate(Packet(5, 2), 4), "future")
        self.assertEqual(gate(Packet(3, 2), 4), "stale")
        rows, counts, _, err = replay("future", True)
        self.assertEqual((err, counts["degraded"]), (0, 1))
        self.assertIn("wheel:future", rows[3][3])
        self.assertEqual(replay("future", False)[1]["normal"], 8)

    def test_weak_distinct_from_missing(self):
        rows, _, _, _ = replay("weak", True)
        self.assertIn("other:weak", rows[3][3])
        self.assertIn("other:usable", rows[3][3])
        self.assertEqual(rows[3][2], "degraded")

    def test_retains_denominator_and_gap(self):
        rows, states, n, err = replay("collision", True)
        self.assertEqual((len(rows), n, err), (8, 3, 0))
        self.assertEqual(states["unavailable"], 5)
        self.assertEqual(sum(states.values()), STEPS)
        self.assertEqual(rows[-1][1], None)
        self.assertIn("history_gap", rows[4][3])

    def test_closed_scenario_matrix(self):
        for case in CASES:
            for guard in (False, True):
                rows, states, n, _ = replay(case, guard)
                self.assertEqual([r[0] for r in rows], list(range(1, 9)))
                self.assertEqual(n + states["unavailable"], STEPS)


def main():
    for case in CASES:
        for guard in (False, True):
            _, states, n, err = replay(case, guard)
            print(f"{case:9} {'guard' if guard else 'plain':5} valid={n}/{STEPS} "
                  f"normal={states['normal']} degraded={states['degraded']} "
                  f"unavailable={states['unavailable']} max_error_valid={err}")


if __name__ == "__main__":
    if sys.argv[1:] == ["--test"]:
        unittest.main(argv=[sys.argv[0]], verbosity=2)
    elif sys.argv[1:]:
        raise SystemExit("usage: acceptance.py [--test]")
    else:
        main()
