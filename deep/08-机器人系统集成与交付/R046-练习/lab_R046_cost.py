"""Offline integer accounting. No utilization measurement or real profiling."""
from dataclasses import dataclass
from fractions import Fraction as Q
import unittest


@dataclass(frozen=True)
class Trace:
    business: tuple
    observed: tuple
    skipped: tuple
    dropped: tuple
    busy: int
    pending: tuple


def play(mode, depth=2):
    if mode not in ("off","all","half") or depth < 1:
        raise ValueError("bad thought experiment")
    waiting, events = [], []
    done, observed, skipped, dropped = [], [], [], []
    busy = 0
    for tick in range(12):
        if tick < 6:
            waiting.append(tick)
            if mode == "half" and tick % 2:
                skipped.append(tick)
            elif mode != "off":
                if len(events) >= depth:
                    dropped.append(tick)
                else:
                    events.append(tick)
        # An instrumentation-first slot on odd ticks is reserved only if used.
        if tick % 2 and events:
            observed.append(events.pop(0))
        elif waiting:
            born = waiting.pop(0)
            done.append((born,tick,tick-born))
        else:
            continue
        busy += 1
    return Trace(tuple(done),tuple(observed),tuple(skipped),tuple(dropped),busy,tuple(events))


def utilization(trace):
    return Q(trace.busy,12)


class Tests(unittest.TestCase):
    def test_baseline(self):
        t = play("off")
        self.assertEqual(t.business,tuple((i,i,0) for i in range(6)))
        self.assertEqual(utilization(t),Q(1,2))

    def test_full(self):
        t = play("all")
        self.assertEqual(t.business,((0,0,0),(1,2,1),(2,4,2),(3,6,3),(4,8,4),(5,9,4)))
        self.assertEqual((t.observed,t.dropped,t.pending),((0,1,2,4),(3,5),()))
        self.assertEqual(utilization(t),Q(5,6))

    def test_sampling_is_not_overflow(self):
        t = play("half")
        self.assertEqual((t.observed,t.skipped,t.dropped),((0,2,4),(1,3,5),()))
        self.assertEqual(t.business[-1],(5,8,3))
        self.assertEqual(utilization(t),Q(3,4))

    def test_conservation_and_equal_business(self):
        for mode in ("all","half"):
            t = play(mode)
            self.assertCountEqual(t.observed+t.skipped+t.dropped+t.pending,range(6))
            self.assertEqual([i for i,_,_ in t.business],list(range(6)))
            self.assertEqual(t.busy, len(t.business)+len(t.observed))

    def test_deeper_changes_budget(self):
        t = play("all",4)
        self.assertEqual(t.dropped,())
        self.assertEqual(t.busy,12)
        self.assertEqual(t.business[-1],(5,10,5))

    def test_invalid(self):
        with self.assertRaises(ValueError):
            play("some")
        with self.assertRaises(ValueError):
            play("all",0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
