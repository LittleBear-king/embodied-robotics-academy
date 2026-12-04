"""Integrated synthetic observation-to-reward replay, without external inputs."""
from dataclasses import dataclass
from fractions import Fraction as Q
from itertools import permutations, product
import json
import sys
import unittest

VERSION = "paper-observation-v1"


@dataclass(frozen=True)
class Sample:
    epoch: int
    tick_ms: int
    arrival_ms: int
    speed_code: int
    target_code: int


ROWS = (Sample(0, 0, 0, -1, 1), Sample(1, 0, 0, -1, 1),
        Sample(1, 10, 30, 0, 1), Sample(1, 20, 20, 0, 1))
EVENTS = (0, 10, 20, 30)


def window(rows, epoch, cutoff):
    history = []
    for time in (cutoff-10, cutoff):
        found = [s for s in rows if s.epoch == epoch and s.tick_ms == time
                 and 0 <= time <= s.arrival_ms <= cutoff]
        if len(found) > 1:
            raise ValueError("duplicate eligible slot")
        history.append(None if not found else (found[0].speed_code, found[0].target_code))
    return tuple(history)


def policy(history, swap):
    latest = history[-1]
    if latest is None:
        return 0
    speed, target = latest if not swap else latest[::-1]
    return (target > speed) - (target < speed)


def run(rows=ROWS, events=EVENTS, swap=False, hidden_case=0):
    # hidden_case exists only for the analyst's paired control, not the policy.
    if hidden_case not in (0, 1):
        raise ValueError("unknown analyst fixture")
    x = 0
    last = -20
    raw_total = Q(0)
    adjusted_total = Q(0)
    records = []
    for t in events:
        if t - last < 20:
            records.append({"ms": t, "status": "too_soon"})
            continue
        h = window(rows, 1, t)
        a = policy(h, swap)
        if a not in (-1, 0, 1):
            raise ValueError("outside action space")
        samples = []
        start = x
        exposure = 0
        for _ in range(2):
            x += a
            samples.append(x)
            exposure += abs(2+2*hidden_case-x)*10
        p = x - start
        raw = Q(p) - Q(exposure, 100)
        adjusted = max(Q(-1), min(Q(1), raw/2))
        raw_total += raw
        adjusted_total += adjusted
        records.append({"ms": t, "status": "adopted", "history": h, "action": a,
                        "positions_mm": samples, "progress_mm": p, "exposure_mm_ms": exposure,
                        "raw": str(raw), "adjusted": str(adjusted)})
        last = t
    return {"records": records, "x_mm": x, "raw": str(raw_total),
            "adjusted": str(adjusted_total)}


def report():
    return {"version": VERSION, "time_unit": "ms", "position_unit": "mm",
            "observation_unit": "1 (fixed rank codes, not physical values)",
            "step_ms": 10, "decoder": "1 mm per inner step per action code",
            "reward_weights": ["1 reward/mm", "1/100 reward/(mm*ms)"],
            "reward_transform": "raw /(2 reward); clamp to [-1,1]",
            "clean": run(), "swapped": run(swap=True),
            "alternate_scoring_reference": run(hidden_case=1)}


class Checks(unittest.TestCase):
    def test_reference_replay(self):
        a = run()
        self.assertEqual([r["status"] for r in a["records"]],
                         ["adopted", "too_soon", "adopted", "too_soon"])
        self.assertEqual((a["x_mm"], a["raw"], a["adjusted"]), (4, "18/5", "9/5"))

    def test_same_shape_swap_fails(self):
        a, b = run(), run(swap=True)
        self.assertEqual(a["records"][0]["history"], b["records"][0]["history"])
        self.assertEqual(b["records"][0]["action"], -1)
        self.assertEqual((b["x_mm"], b["raw"], b["adjusted"]), (-4, "-29/5", "-2"))

    def test_recovery_and_no_backfill(self):
        self.assertEqual(window(ROWS, 1, 0), (None, (-1, 1)))
        self.assertEqual(window(ROWS, 1, 20), (None, (0, 1)))
        self.assertEqual(window(ROWS, 1, 30), ((0, 1), None))
        self.assertEqual(policy(window(ROWS, 1, 30), False), 0)
        self.assertEqual(window(ROWS, 0, 0), (None, (-1, 1)))
        with self.assertRaises(ValueError):
            window(ROWS + (ROWS[1],), 1, 0)

    def test_independent_ingestion_order(self):
        for rows in permutations(ROWS):
            self.assertEqual(run(rows), run())

    def test_no_hidden_channel(self):
        a, b = run(hidden_case=0), run(hidden_case=1)
        self.assertEqual([(r.get("history"), r.get("action")) for r in a["records"]],
                         [(r.get("history"), r.get("action")) for r in b["records"]])
        self.assertNotEqual(a["raw"], b["raw"])
        self.assertEqual(run((Sample(0, 0, 0, -1, 1),), (0,))["records"][0]["action"], 0)

    def test_independent_closed_form(self):
        for u, v, gap in product((-1, 0, 1), (-1, 0, 1), range(20, 31)):
            rows = (Sample(1, 0, 0, 0, u), Sample(1, gap, gap, 0, v))
            actual = run(rows, (0, gap))
            points = (u, 2*u, 2*u+v, 2*u+2*v)
            raw = [sum(points[:2])-u-Q(sum(abs(p-2) for p in points[:2]), 10),
                   2*v-Q(sum(abs(p-2) for p in points[2:]), 10)]
            self.assertEqual(actual["x_mm"], 2*(u+v))
            self.assertEqual(actual["raw"], str(sum(raw)))


if __name__ == "__main__":
    if sys.argv[1:] == ["report"]:
        print(json.dumps(report(), sort_keys=True))
    else:
        unittest.main(verbosity=2)
