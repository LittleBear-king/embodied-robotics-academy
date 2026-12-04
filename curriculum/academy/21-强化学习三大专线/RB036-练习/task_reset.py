"""Deterministic paper reset, with no external inputs or simulated engine."""
from dataclasses import dataclass, replace
from itertools import product
import json
import sys
import unittest


@dataclass(frozen=True)
class State:
    epoch: int = 0
    tick: int = 0
    x_mm: int = 0
    pending_mm: int = 0
    score_mm: int = 0
    limit: int = 2
    closed: bool = False


@dataclass(frozen=True)
class Action:
    epoch: int
    seq: int
    delta_mm: int


def reset(s, revision, start_mm, limit):
    if (revision != "paper-reset-v1" or type(start_mm) is not int
            or abs(start_mm) > 3 or type(limit) is not int or not 1 <= limit <= 4):
        return s, "bad_reset"
    return State(epoch=s.epoch+1, x_mm=start_mm, limit=limit), "reset"


def step(s, a):
    if a.epoch != s.epoch:
        return s, "wrong_epoch", None
    if s.closed:
        return s, "closed", None
    if a.seq != s.tick:
        return s, "wrong_sequence", None
    if type(a.delta_mm) is not int or abs(a.delta_mm) > 3:
        return s, "bad_delta", None
    x = s.x_mm + s.pending_mm
    return replace(s, tick=s.tick+1, x_mm=x, pending_mm=a.delta_mm,
                   score_mm=s.score_mm+x, closed=s.tick+1 == s.limit), "step", x


def obs(s):
    return {"epoch": s.epoch, "sample_slot": s.tick, "x_mm": s.x_mm}


def dirty():
    s = State()
    for a in [Action(0, 0, 2), Action(0, 1, 3)]:
        s, _, _ = step(s, a)
    return s


def report():
    old = dirty()
    clean, reset_status = reset(old, "paper-reset-v1", 0, 2)
    shallow = replace(old, epoch=clean.epoch, tick=0, x_mm=0, closed=False)
    a = Action(clean.epoch, 0, 1)
    c, _, _ = step(clean, a)
    w, _, _ = step(shallow, a)
    return {"schema": "paper-reset-v1", "distance_unit": "mm",
            "time_unit": "task_slot", "old": obs(old), "first": obs(clean),
            "reset_status": reset_status, "wrong_epoch": step(clean, Action(0, 0, 2))[1],
            "clean_first_step": [c.x_mm, c.score_mm],
            "shallow_first_step": [w.x_mm, w.score_mm]}


class Verification(unittest.TestCase):
    def test_reset_reconstructs_dirty(self):
        old = dirty()
        self.assertEqual((old.x_mm, old.pending_mm, old.score_mm, old.closed), (2, 3, 2, True))
        self.assertEqual(reset(old, "paper-reset-v1", 0, 2), (State(epoch=1), "reset"))
        self.assertEqual(old.pending_mm, 3)

    def test_visible_equal_not_state_equal(self):
        r = report()
        self.assertEqual(r["first"], {"epoch": 1, "sample_slot": 0, "x_mm": 0})
        self.assertEqual(r["clean_first_step"], [0, 0])
        self.assertEqual(r["shallow_first_step"], [3, 5])

    def test_generation_and_duplicate(self):
        s, _ = reset(dirty(), "paper-reset-v1", 0, 2)
        self.assertEqual(step(s, Action(0, 0, 2)), (s, "wrong_epoch", None))
        self.assertEqual(step(s, Action(2, 0, 2)), (s, "wrong_epoch", None))
        a = Action(1, 0, 0)
        t, why, outcome = step(s, a)
        self.assertEqual((why, outcome), ("step", 0))
        self.assertEqual(step(t, a), (t, "wrong_sequence", None))
        u, _ = reset(t, "paper-reset-v1", 0, 2)
        self.assertEqual(step(u, a), (u, "wrong_epoch", None))

    def test_invalid_reset_does_not_commit(self):
        s = dirty()
        for rev, x, limit in [("future", 0, 2), ("paper-reset-v1", True, 2),
                              ("paper-reset-v1", -4, 2), ("paper-reset-v1", 0, 0)]:
            self.assertEqual(reset(s, rev, x, limit), (s, "bad_reset"))

    def test_first_and_last_boundaries(self):
        s, _ = reset(dirty(), "paper-reset-v1", -3, 1)
        self.assertEqual(obs(s), {"epoch": 1, "sample_slot": 0, "x_mm": -3})
        self.assertEqual(step(s, Action(1, 0, True)), (s, "bad_delta", None))
        t, why, outcome = step(s, Action(1, 0, 3))
        self.assertEqual((why, outcome, t.closed, t.score_mm), ("step", -3, True, -3))
        self.assertEqual(step(t, Action(1, 1, 0)), (t, "closed", None))

    def test_independent_prefix_sum_grid(self):
        # Whole trajectory oracles expressed in terms of the input, not state records.
        for start, limit, values in product(range(-3, 4), range(1, 5),
                                             product((-2, 0, 2), repeat=4)):
            s, _ = reset(dirty(), "paper-reset-v1", start, limit)
            for k in range(1, limit+1):
                s, why, outcome = step(s, Action(1, k-1, values[k-1]))
                self.assertEqual((why, outcome, s.score_mm, s.closed),
                                 ("step", start+sum(values[:k-1]),
                                  k*start+sum((k-i-1)*d for i, d in enumerate(values[:k-1])),
                                  k == limit))


if __name__ == "__main__":
    if sys.argv[1:] == ["report"]:
        print(json.dumps(report(), ensure_ascii=True, sort_keys=True))
    else:
        unittest.main(verbosity=2)
