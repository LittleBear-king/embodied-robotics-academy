from dataclasses import dataclass, replace
from fractions import Fraction as F
from itertools import product
import sys
import unittest

@dataclass(frozen=True)
class State:
    tick: int = 0
    adopted: F = F(0)

@dataclass(frozen=True)
class Request:
    tick: int
    q: int
    unit: str = "mrad"
    time_unit: str = "ms"
    revision: str = "rate-paper-v1"
    axis: str = "paper-A"
    epoch: int = 1

def step(s, req):
    for ok, label in (
        (req.revision == "rate-paper-v1", "VERSION"),
        (req.unit == "mrad" and req.time_unit == "ms", "UNIT"),
        (req.axis == "paper-A" and type(req.epoch) is int and req.epoch == 1, "IDENTITY"),
        (type(req.tick) is int and type(req.q) is int, "VALUE"),
    ):
        if not ok:
            return s, label, None, None
    dt = req.tick - s.tick
    if dt <= 0:
        return s, "TIME_ORDER", None, None
    if dt > 40:
        return s, "GAP_UNKNOWN", None, None
    requested = F(req.q) - s.adopted
    low, high = F(-dt, 4), F(dt, 2)
    adopted = min(high, max(low, requested))
    return State(req.tick, s.adopted + adopted), (
        "LIMITED" if adopted != requested else "EXACT"), requested, adopted

@dataclass(frozen=True)
class Observation:
    tick: int
    q: int
    source: str = "independent-paper"
    revision: str = "rate-paper-v1"
    axis: str = "paper-A"
    unit: str = "mrad"
    time_unit: str = "ms"
    epoch: int = 1

def observed_rate(a, b, expected):
    for x, t in zip((a, b), expected):
        if (x is None or x.source != "independent-paper"
                or x.revision != "rate-paper-v1" or x.axis != "paper-A"
                or type(x.epoch) is not int or x.epoch != 1
                or x.unit != "mrad" or x.time_unit != "ms"
                or type(x.tick) is not int or x.tick != t
                or type(x.q) is not int):
            return "UNKNOWN", None
    if not (0 < b.tick - a.tick <= 40):
        return "UNKNOWN", None
    r = F(b.q - a.q, b.tick - a.tick)
    return ("SAMPLE_WITHIN" if F(-1, 4) <= r <= F(1, 2) else "SAMPLE_OUTSIDE"), r

class Checks(unittest.TestCase):
    def test_same_jump_different_dt(self):
        self.assertEqual(step(State(), Request(10, 12)),
                         (State(10, F(5)), "LIMITED", F(12), F(5)))
        self.assertEqual(step(State(), Request(20, 12)),
                         (State(20, F(10)), "LIMITED", F(12), F(10)))
        self.assertEqual(step(State(), Request(24, 12))[1], "EXACT")

    def test_reverse_and_reference(self):
        s = step(State(), Request(10, 12))[0]
        self.assertEqual(step(s, Request(20, -10)),
                         (State(20, F(5, 2)), "LIMITED", F(-15), F(-5, 2)))
        self.assertEqual(step(s, Request(20, 5))[1:], ("EXACT", 0, 0))
        self.assertEqual(step(State(), Request(12, -3))[1], "EXACT")

    def test_rejections_no_rebase(self):
        s = State(10, F(5))
        ok = Request(20, 0)
        for r, reason in (
            (replace(ok, tick=10), "TIME_ORDER"), (replace(ok, tick=9), "TIME_ORDER"),
            (replace(ok, tick=51), "GAP_UNKNOWN"), (replace(ok, q=True), "VALUE"),
            (replace(ok, unit="rad"), "UNIT"), (replace(ok, time_unit="s"), "UNIT"),
            (replace(ok, epoch=0), "IDENTITY"), (replace(ok, axis="paper-B"), "IDENTITY"),
            (replace(ok, revision="previous"), "VERSION"),
        ):
            self.assertEqual(step(s, r), (s, reason, None, None))
        self.assertEqual(step(s, Request(50, 0))[1], "EXACT")

    def test_independent_observation(self):
        a = Observation(0, 0)
        for b, result in ((Observation(10, 5), ("SAMPLE_WITHIN", F(1, 2))),
                          (Observation(10, 7), ("SAMPLE_OUTSIDE", F(7, 10))),
                          (Observation(10, -3), ("SAMPLE_OUTSIDE", F(-3, 10))),
                          (Observation(10, 0), ("SAMPLE_WITHIN", F(0))),
                          (None, ("UNKNOWN", None)),
                          (Observation(10, 5, "command-echo"), ("UNKNOWN", None)),
                          (Observation(9, 5), ("UNKNOWN", None))):
            self.assertEqual(observed_rate(a, b, (0, 10)), result)

    def test_same_endpoints_hide_peak(self):
        a, b = Observation(0, 0), Observation(20, 8)
        self.assertEqual(observed_rate(a, b, (0, 20)), ("SAMPLE_WITHIN", F(2, 5)))
        mid = Observation(10, 8)
        self.assertEqual(observed_rate(a, mid, (0, 10)), ("SAMPLE_OUTSIDE", F(4, 5)))
        self.assertEqual(observed_rate(mid, b, (10, 20)), ("SAMPLE_WITHIN", F(0)))

    def test_grid(self):
        count = 0
        for start, target, dt in product(range(-4, 5), range(-7, 8), range(1, 41)):
            s = State(20, F(start))
            out, tag, _, delta = step(s, Request(20 + dt, target))
            delta4 = 4 * (target - start)
            legal = range(-dt, 2 * dt + 1)
            nearest = min(legal, key=lambda x: abs(delta4 - x))
            self.assertEqual(delta, F(nearest, 4))
            self.assertEqual(out.adopted, F(start) + delta)
            self.assertEqual(tag, "EXACT" if delta4 in legal else "LIMITED")
            count += 1
        self.assertEqual(count, 5400)

def report():
    print("rate-paper-v1; mrad; ms; range=-1/4..1/2 mrad/ms; physical=UNVERIFIED")
    for name, s, req in (
        ("short-step", State(), Request(10, 12)),
        ("long-step", State(), Request(20, 12)),
        ("reverse", State(10, F(5)), Request(20, -10)),
        ("equal-time", State(10, F(5)), Request(10, 0)),
        ("gap", State(10, F(5)), Request(51, 0)),
    ):
        out, tag, raw, applied = step(s, req)
        print(name, req.tick, req.q, out.tick, out.adopted, tag, raw, applied)
    a = Observation(0, 0)
    for label, b, t in (("observed-inside", Observation(10, 5), 10),
                         ("observed-outside", Observation(10, 7), 10),
                         ("missing", None, 10),
                         ("coarse-inside", Observation(20, 8), 20),
                         ("first-half-outside", Observation(10, 8), 10)):
        status, rate = observed_rate(a, b, (0, t))
        print(label, status, rate)
    print("grid=5400")

if __name__ == "__main__":
    if sys.argv[1:] == ["report"]:
        report()
    else:
        unittest.main()
