"""Inert paper recovery labels. No enable, permission, or actions."""
from dataclasses import dataclass, replace
from math import isfinite
import unittest


@dataclass(frozen=True)
class State:
    last: int = -1
    last_bad: int = 0
    good: int = 0
    label: str = "withheld"


def step(state, tick, quality, note=False):
    if tick <= state.last or tick < 0 or type(note) is not bool:
        raise ValueError("invalid fictional row")
    if quality is not None and (not isfinite(quality) or not 0 <= quality <= 1):
        raise ValueError("invalid fictional quality")
    if quality is None or quality < .4:
        return State(tick, tick, 0, "withheld")
    if state.last >= 0 and tick > state.last + 1:
        state = State(tick-1, tick-1, 0, "withheld")
    if state.label == "review-candidate":
        return replace(state, last=tick)
    if quality < .7:
        return State(tick, state.last_bad, 0, "withheld")
    good = state.good+1 if tick == state.last+1 else 1
    ok = good >= 2 and tick-state.last_bad >= 3 and note
    return State(tick, state.last_bad, good, "review-candidate" if ok else "withheld")


class Tests(unittest.TestCase):
    def test_needs_count_cool_window_and_note(self):
        s = step(State(), 0, .2)
        s = step(s, 1, .9, True)
        s = step(s, 2, .9, True)
        self.assertEqual(s.label, "withheld")
        self.assertEqual(step(s, 3, .9).label, "withheld")
        self.assertEqual(step(s, 3, .9, True).label, "review-candidate")

    def test_hysteresis_and_reset(self):
        s = State(3, 0, 3, "review-candidate")
        self.assertEqual(step(s, 4, .5).label, "review-candidate")
        self.assertEqual(step(State(3, 0, 1), 4, .5).good, 0)
        self.assertEqual(step(s, 4, .39), State(4, 4, 0, "withheld"))

    def test_gap_and_unknown(self):
        s = State(2, 0, 1, "withheld")
        self.assertEqual(step(s, 4, .9, True).good, 1)
        self.assertEqual(step(s, 3, None, True), State(3, 3, 0, "withheld"))
        old = State(3, 0, 3, "review-candidate")
        self.assertEqual(step(old, 6, .9, True), State(6, 5, 1, "withheld"))

    def test_flicker_not_candidate(self):
        s = State()
        for t, q in enumerate([.9, .6, .9, .6, .9, .6]):
            s = step(s, t, q, True)
            self.assertEqual(s.label, "withheld")

    def test_bad_input_rejected(self):
        for tick, q in [(-1, .9), (0, float("nan")), (0, 1.2)]:
            with self.assertRaises(ValueError):
                step(State(), tick, q)


if __name__ == "__main__":
    unittest.main(verbosity=2)
