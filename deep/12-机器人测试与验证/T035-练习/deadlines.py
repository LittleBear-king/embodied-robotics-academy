"""Synthetic queue/replay clock accounting, no real-time or robot access."""
from dataclasses import dataclass
from fractions import Fraction as Q
import sys
import unittest


@dataclass(frozen=True)
class Receipt:
    slot: int
    sim: int
    release: Q
    finish: Q
    wait: Q
    service: int
    deadline: Q

    @property
    def late(self):
        return self.finish > self.deadline


def replay(work, *, sim_step=10, factor=Q(1)):
    if type(sim_step) is not int or sim_step <= 0:
        raise ValueError("positive integer virtual step required")
    if type(factor) not in (Q, int) or factor <= 0:
        raise ValueError("positive exact simulation-to-host ratio required")
    budget = Q(sim_step) / factor
    history = []
    prior_finish = Q(0)
    for i, cost in enumerate(work):
        if type(cost) is not int or cost <= 0:
            raise ValueError("need positive synthetic host service duration")
        release = i*budget
        start = max(release, prior_finish)
        prior_finish = start + cost
        history.append(Receipt(i, i*sim_step, release, prior_finish,
                               start-release, cost, release+budget))
    return history


def classify(rows):
    if len(rows) < 3:
        return "short-window"
    if not any(r.late for r in rows):
        return "on-time"
    last = rows[-3:]
    if all(r.late for r in last) and all(a.wait < b.wait for a,b in zip(last,last[1:])):
        return "persistent-in-window"
    if any(r.late for r in rows[:-2]) and all(not r.late and r.wait == 0 for r in rows[-2:]):
        return "recovered-in-window"
    return "unresolved-in-window"


def elapsed(old, now):
    if (type(old) is not tuple or type(now) is not tuple or len(old) != 3 or len(now) != 3
        or old[:2] != now[:2] or type(old[2]) is not int or type(now[2]) is not int
        or old[2] < 0 or now[2] < old[2]):
        raise ValueError("mixed clock/session or backward time")
    return now[2]-old[2]


def timed_out(old, now, budget):
    if type(budget) is not int or budget < 0:
        raise ValueError("nonnegative budget required")
    return elapsed(old, now) > budget


class Tests(unittest.TestCase):
    def test_manual_burst_and_recovery(self):
        rows = replay([3,3,3,24,3,3,3,3])
        self.assertEqual([r.wait for r in rows], [0,0,0,0,14,7,0,0])
        self.assertEqual([r.slot for r in rows if r.late], [3,4])
        self.assertEqual(classify(rows), "recovered-in-window")

    def test_persistent_visible_only_as_bounded_claim(self):
        rows = replay([12]*8)
        self.assertEqual([r.wait for r in rows], list(range(0,16,2)))
        self.assertEqual(rows[-1].finish, 96)
        self.assertEqual(classify(rows), "persistent-in-window")
        self.assertEqual(classify(rows[:2]), "short-window")
        self.assertEqual(classify(replay([3,3,3,24])), "unresolved-in-window")

    def test_factor_budget_and_boundary(self):
        self.assertEqual(classify(replay([10]*8)), "on-time")
        self.assertEqual(classify(replay([6]*8)), "on-time")
        faster = replay([6]*8, factor=Q(2))
        self.assertEqual(classify(faster), "persistent-in-window")
        self.assertEqual(faster[-1].sim, 70)
        self.assertEqual(faster[-1].release, 35)
        self.assertEqual(replay([1,1], factor=Q(3,2))[1].release, Q(20,3))

    def test_distinct_domains_pause_and_identity(self):
        s = ("virtual","A",50)
        h = ("host","A",210)
        self.assertFalse(timed_out(s, s, 10))
        self.assertTrue(timed_out(h, ("host","A",261), 50))
        self.assertFalse(timed_out(h, ("host","A",260), 50))
        for stamp in (("host","A",50), ("virtual","B",50), ("virtual","A",49)):
            with self.assertRaises(ValueError):
                elapsed(s, stamp)

    def test_sum_can_disguise_tail(self):
        rows = replay([3,3,3,24,3,3,3,3])
        self.assertLess(Q(sum(r.service for r in rows), len(rows)), 10)
        self.assertEqual(sum(r.late for r in rows), 2)

    def test_invalid_work_and_factor(self):
        for work, factor in (([0], 1), ([True], 1), ([3], 0), ([3], 1.5)):
            with self.assertRaises(ValueError):
                replay(work, factor=factor)


def demo():
    print("Synthetic scheduling receipts, not a measured target")
    for name, work, factor in (("cold", [3]*8, 1), ("burst", [3,3,3,24,3,3,3,3], 1),
                               ("warm-load", [12]*8, 1), ("double-speed", [6]*8, 2)):
        rows = replay(work, factor=factor)
        print(name, classify(rows), "wait", [str(r.wait) for r in rows],
              "late slots", [r.slot for r in rows if r.late],
              "last finish", rows[-1].finish)
    print("paused virtual timeout", timed_out(("virtual","A",50), ("virtual","A",50), 10),
          "host timeout", timed_out(("host","A",210), ("host","A",261), 50))


if __name__ == "__main__":
    if sys.argv[1:] == ["--test"]:
        unittest.main(argv=[sys.argv[0]], verbosity=2)
    elif not sys.argv[1:]:
        demo()
    else:
        raise SystemExit("pass no arguments or --test")
