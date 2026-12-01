"""Fictional timelines: no processes, clocks, control paths or files."""
from dataclasses import dataclass
from itertools import pairwise
import unittest


@dataclass(frozen=True)
class Pulse:
    tick: int
    counter: int
    session: str = "classroom"


def watch(pulses, app_ticks, outer_ticks, deadline):
    if deadline < 0 or any(t < 0 for t in outer_ticks) or any(a >= b for a, b in pairwise(outer_ticks)):
        raise ValueError("invalid timeline")
    own = [p for p in pulses if p.session == "classroom"]
    if any(p.tick < 0 or p.counter < 0 for p in own):
        raise ValueError("bad sample")
    if any(a.tick >= b.tick or a.counter > b.counter for a, b in pairwise(own)):
        raise ValueError("not a valid run")
    progress = [p.tick for i, p in enumerate(own)
                if i == 0 or p.counter > own[i-1].counter]
    report = []
    for tick in outer_ticks:
        history = [x for x in progress if x <= tick]
        if not history:
            status = "unknown"
        elif tick-history[-1] > deadline:
            status = "no-fresh-progress"
        else:
            status = "fresh"
        report.append((tick, tick in app_ticks, status))
    return report


class Tests(unittest.TestCase):
    def test_blocked_app_still_visible_outside(self):
        self.assertEqual(watch([Pulse(0, 1), Pulse(1, 2)], {0, 1}, [1, 3, 4], 2),
                         [(1, True, "fresh"), (3, False, "fresh"),
                          (4, False, "no-fresh-progress")])

    def test_repeats_not_progress(self):
        self.assertEqual(watch([Pulse(0, 1), Pulse(1, 1), Pulse(2, 1)], {0, 2}, [2], 1),
                         [(2, True, "no-fresh-progress")])

    def test_no_outer_slot_no_observable_result(self):
        self.assertEqual(watch([Pulse(0, 1)], {0}, [0], 2), [(0, True, "fresh")])

    def test_no_bootstrap_from_foreign_or_future(self):
        self.assertEqual(watch([Pulse(0, 1, "different"), Pulse(4, 1)], {0, 4}, [0, 4], 1),
                         [(0, True, "unknown"), (4, True, "fresh")])

    def test_invalid_counter_reset_in_one_run(self):
        with self.assertRaises(ValueError):
            watch([Pulse(0, 3), Pulse(1, 1)], set(), [1], 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
