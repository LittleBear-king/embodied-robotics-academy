"""Virtual multirate scheduler receipt; no clocks, services or device access."""
from collections import Counter
from dataclasses import dataclass
from fractions import Fraction
import sys
import unittest


@dataclass(frozen=True)
class Grid:
    tick: int = 2
    control: int = 10
    sensor: int = 6
    phase: int = 0
    delay: int = 4
    end: int = 62

    def check(self):
        if any(type(v) is not int for v in vars(self).values()):
            raise ValueError("integer virtual milliseconds only")
        if min(self.tick, self.control, self.sensor, self.end) <= 0:
            raise ValueError("positive periods and window required")
        if not (0 <= self.phase < self.control and self.delay >= 0):
            raise ValueError("bad phase or delay")
        if any(v % self.tick for v in (self.control, self.sensor, self.phase, self.delay)):
            raise ValueError("this bridge needs tick-aligned releases")


def expected(g):
    g.check()
    return {t: ((t-g.delay)//g.sensor)*g.sensor if t >= g.delay else None
            for t in range(g.phase, g.end, g.control)}


def simulate(g, variant="correct"):
    g.check()
    if variant not in ("correct", "slots", "late_bind", "retro"):
        raise ValueError("unknown synthetic variant")
    rows, pending = [], {}
    held = None
    for t in range(0, g.end, g.tick):
        if t % g.sensor == 0:
            pending[t+g.delay] = t
        ready = pending.pop(t, None)
        if variant != "late_bind" and ready is not None:
            held = ready
        phase = (g.phase+g.tick) % g.control if variant == "retro" else g.phase
        if t % g.control == phase:
            if (variant, t) != ("slots", 30):
                rows.append((t, held))
                if (variant, t) == ("slots", 40):
                    rows.append((t, held))
        if variant == "late_bind" and ready is not None:
            held = ready
    return rows


def audit(g, rows):
    goal = expected(g)
    count = Counter(t for t, _ in rows)
    return dict(missing=sorted(set(goal)-set(count)),
                unexpected=sorted(set(count)-set(goal)),
                duplicate=sorted(t for t, n in count.items() if n > 1),
                wrong_sample=[(t, src, goal[t]) for t, src in rows
                              if t in goal and src != goal[t]],
                noncausal=[(t, src) for t, src in rows
                           if src is not None and (src < 0 or src % g.sensor or src+g.delay > t)])


class Checks(unittest.TestCase):
    def test_independently_derived_schedule(self):
        g = Grid()
        expected_rows = [(0, None), (10, 6), (20, 12), (30, 24),
                         (40, 36), (50, 42), (60, 54)]
        self.assertEqual(simulate(g), expected_rows)
        self.assertFalse(any(audit(g, expected_rows).values()))

    def test_missing_duplicate_cancel_total(self):
        g = Grid()
        b = simulate(g, "slots")
        self.assertEqual(len(simulate(g)), len(b))
        self.assertEqual(audit(g, b)["missing"], [30])
        self.assertEqual(audit(g, b)["duplicate"], [40])

    def test_phase_is_not_frequency(self):
        g = Grid(end=60)
        a = audit(g, simulate(g, "retro"))
        self.assertEqual(len(a["missing"]), len(a["unexpected"]))
        self.assertEqual(a["unexpected"][:2], [2, 12])

    def test_equal_release_incorrect_order(self):
        g = Grid()
        faults = audit(g, simulate(g, "late_bind"))
        self.assertEqual(faults["wrong_sample"], [(10, 0, 6), (40, 30, 36)])
        self.assertFalse(faults["noncausal"])

    def test_hold_is_not_duplicate_and_future_is_visible(self):
        g = Grid(control=4, sensor=10, delay=2, end=30)
        rows = simulate(g)
        self.assertEqual([t for t, s in rows if s == 0], [4, 8])
        self.assertFalse(any(audit(g, rows).values()))
        self.assertEqual(audit(g, [(0, 0)])["noncausal"], [(0, 0)])

    def test_no_silent_rounding_and_window_end(self):
        for g in (Grid(control=9), Grid(delay=3), Grid(tick=0), Grid(phase=-1)):
            with self.assertRaises(ValueError):
                simulate(g)
        self.assertNotIn(60, expected(Grid(end=60)))
        # Exact virtual periods, not current computer cycle.
        self.assertEqual(Fraction(1000, Grid().control), 100)


def demo():
    for mode in ("correct", "slots", "retro", "late_bind"):
        g = Grid()
        trace = simulate(g, mode)
        print(mode, trace)
        print(audit(g, trace))


if __name__ == "__main__":
    if sys.argv[1:] == ["--test"]:
        unittest.main(argv=[sys.argv[0]], verbosity=2)
    elif not sys.argv[1:]:
        demo()
    else:
        raise SystemExit("pass no arguments or --test")
