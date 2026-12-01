"""Synthetic single-station time ledger; no real equipment or rates."""
from dataclasses import dataclass, replace
from fractions import Fraction as Q
import sys
import unittest


@dataclass(frozen=True)
class Interval:
    begin: int
    end: int
    label: str


TIME = (
    Interval(0, 20, "planned-excluded"),
    Interval(20, 30, "planned-window-changeover"),
    Interval(30, 70, "running"),
    Interval(70, 85, "planned-window-unplanned-stop"),
    Interval(85, 120, "running"),
)


def measure(intervals=TIME, total=60, good=54, ideal=Q(1), end=120):
    if not 0 <= good <= total or ideal <= 0:
        raise ValueError("invalid synthetic count or ideal time")
    left = 0
    span = {}
    for interval in sorted(intervals, key=lambda r: r.begin):
        if interval.begin != left or interval.end <= interval.begin:
            raise ValueError("gap, overlap or invalid interval")
        span[interval.label] = span.get(interval.label, 0)+interval.end-interval.begin
        left = interval.end
    if left != end or set(span)-{
        "planned-excluded", "planned-window-changeover", "planned-window-unplanned-stop", "running"
    }:
        raise ValueError("unclosed window or unknown cause")
    outside, running = span.get("planned-excluded", 0), span.get("running", 0)
    planned = end-outside
    if total*ideal > running:
        raise ValueError("incompatible speed model")
    if not planned or not running or not total:
        return {"state": "missing-rate-denominator"}
    a, p, q = Q(running, planned), (total*ideal)/running, Q(good, total)
    return {
        "rates": (a, p, q, a*p*q),
        "good_per_planned_minute": Q(good, planned),
        "good_per_calendar_minute": Q(good, end),
        "minutes": (outside, planned-running, running-total*ideal, (total-good)*ideal, good*ideal),
    }


class Test(unittest.TestCase):
    def test_exact_rates_and_independent_time_waterfall(self):
        r = measure()
        self.assertEqual(r["rates"], (Q(3,4), Q(4,5), Q(9,10), Q(27,50)))
        self.assertEqual(r["minutes"], (20, 25, 15, 6, 54))
        self.assertEqual(sum(r["minutes"]), 120)

    def test_two_throughput_denominators(self):
        r = measure()
        self.assertEqual(r["good_per_planned_minute"], Q(27,50))
        self.assertEqual(r["good_per_calendar_minute"], Q(9,20))
        self.assertEqual(measure(ideal=Q(1,2))["rates"][3], Q(27,100))

    def test_gap_and_overlap_neither_count_as_running(self):
        for new_start in (69, 71):
            bad = TIME[:3]+(replace(TIME[3], begin=new_start),)+TIME[4:]
            with self.assertRaisesRegex(ValueError, "gap, overlap"):
                measure(bad)

    def test_unknown_label_and_empty_denominator(self):
        with self.assertRaisesRegex(ValueError, "unknown cause"):
            measure(TIME[:1]+(replace(TIME[1], label="unknown"),)+TIME[2:])
        self.assertEqual(measure(total=0, good=0), {"state": "missing-rate-denominator"})


if __name__ == "__main__":
    if sys.argv[1:] == ["--test"]:
        unittest.main(argv=[sys.argv[0]], verbosity=2)
    else:
        for k, v in measure().items():
            print(k, v)
