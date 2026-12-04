"""Exact arithmetic for a synthetic reward ledger, no outside inputs."""
from dataclasses import dataclass
from fractions import Fraction as F
from itertools import product
import json
import sys
import unittest


@dataclass(frozen=True)
class Row:
    duration: int
    time_unit: str
    distance: int
    length_unit: str
    error: int
    events: tuple = ()


VERSION = "paper-reward-v1"
TIME = {"ms": F(1, 1000), "s": F(1)}
LENGTH = {"mm": F(1, 1000), "m": F(1)}


def ledger(rows):
    if not rows:
        raise ValueError("missing rows")
    progress = exposure = events = F(0)
    seen = set()
    for r in rows:
        if r.time_unit not in TIME or r.length_unit not in LENGTH:
            raise ValueError("unknown unit")
        if any(type(x) is not int for x in (r.duration, r.distance, r.error)):
            raise ValueError("missing or noninteger value")
        if r.duration <= 0 or r.error < 0:
            raise ValueError("invalid duration or error")
        for e in r.events:
            if type(e) is not str or not e or e in seen:
                raise ValueError("bad event identity")
            seen.add(e)
            events += 3
        progress += 2 * r.distance * LENGTH[r.length_unit]
        exposure -= 4 * r.error * LENGTH[r.length_unit] * r.duration * TIME[r.time_unit]
    return progress, exposure, events, progress + exposure + events


def fixture():
    return ((Row(2, "s", 1, "m", 1, ("goal-A",)),),
            (Row(1000, "ms", 500, "mm", 1000),
             Row(1000, "ms", 500, "mm", 1000, ("goal-A",))))


def wrong_per_row(rows):
    p, _, e, _ = ledger(rows)
    return p + e - 4 * sum(r.error * LENGTH[r.length_unit] for r in rows)


def report():
    coarse, fine = fixture()
    return {"version": VERSION, "canonical_inputs": ["s", "m", "m"],
            "canonical_weights": ["2 reward/m", "4 reward/(m*s)", "3 reward/event"],
            "terms": ["progress", "exposure", "events", "total"],
            "coarse": list(map(str, ledger(coarse))), "fine": list(map(str, ledger(fine))),
            "wrong_no_dt_coarse_fine": [str(wrong_per_row(r)) for r in (coarse, fine)]}


class Checks(unittest.TestCase):
    def test_coarse_fine_and_bad_rates(self):
        a, b = fixture()
        self.assertEqual(ledger(a), (2, -8, 3, -3))
        self.assertEqual(ledger(b), ledger(a))
        self.assertEqual((wrong_per_row(a), wrong_per_row(b)), (1, -3))

    def test_units_and_sign(self):
        self.assertEqual(ledger((Row(2, "s", -1, "m", 1),)),
                         ledger((Row(2000, "ms", -1000, "mm", 1000),)))
        self.assertEqual(ledger((Row(2000, "ms", -1000, "mm", 1000),)), (-2, -8, 0, -10))

    def test_duplicate_event_not_zero(self):
        bad = (Row(1, "s", 0, "m", 0, ("g",)), Row(1, "s", 0, "m", 0, ("g",)))
        with self.assertRaises(ValueError):
            ledger(bad)
        self.assertEqual(ledger((Row(2, "s", 0, "m", 0),)), (0, 0, 0, 0))

    def test_bad_rows(self):
        for r in (Row(1, "tick", 1, "m", 1), Row(1, "s", 1, "cm", 1),
                  Row(0, "s", 1, "m", 1), Row(1, "s", 1, "m", -1),
                  Row(1, "s", 1, "m", None), Row(True, "s", 1, "m", 1)):
            with self.assertRaises(ValueError):
                ledger((r,))
        with self.assertRaises(ValueError):
            ledger(())

    def test_equal_total_not_equal_components(self):
        self.assertEqual(ledger((Row(1, "s", 0, "m", 0),)), (0, 0, 0, 0))
        self.assertEqual(ledger((Row(1, "s", 2, "m", 1),)), (4, -4, 0, 0))

    def test_independent_integer_grid(self):
        for n, ms, dx, mm in product(range(1, 6), range(1, 6), range(-3, 4), range(4)):
            rows = tuple(Row(ms, "ms", dx, "mm", mm, ("g",) if k == 0 else ()) for k in range(n))
            # Entire window measured in millionths of a reward unit.
            p = 2000 * n * dx
            e = -4 * n * mm * ms
            expected = tuple(F(v, 1_000_000) for v in (p, e, 3_000_000, p + e + 3_000_000))
            self.assertEqual(ledger(rows), expected)


if __name__ == "__main__":
    if sys.argv[1:] == ["report"]:
        print(json.dumps(report(), sort_keys=True))
    else:
        unittest.main(verbosity=2)
