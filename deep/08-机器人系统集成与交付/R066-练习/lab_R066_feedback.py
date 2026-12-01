"""Paper feedback validation only; no device, commands, or fallback action."""
from dataclasses import dataclass, replace
from math import isfinite
import unittest


@dataclass(frozen=True)
class Sample:
    tick: int
    position: float
    load: float
    confidence: float
    session: str = "paper"


def assess(sample, previous, tick):
    if sample is None:
        return frozenset({"no-witness"})
    if sample.session != "paper" or not 0 <= tick-sample.tick <= 1:
        return frozenset({"unusable-context"})
    if (not all(isfinite(x) for x in (sample.position, sample.load, sample.confidence))
            or not 0 <= sample.confidence <= 1):
        return frozenset({"invalid-value"})
    flags = set()
    if sample.confidence < 0.6:
        flags.add("low-confidence")
    if abs(sample.load) > 5:
        flags.add("load-limit")
    if (previous is not None and previous.session == sample.session
            and sample.tick - previous.tick == 1 and isfinite(previous.position)):
        if abs(sample.position-previous.position) > 2:
            flags.add("jump")
    else:
        flags.add("jump-not-assessable")
    return frozenset(flags)


class Tests(unittest.TestCase):
    base = Sample(4, 0, 2, 0.9)
    current = Sample(5, 1, 2, 0.9)

    def test_healthy_and_equal_bounds(self):
        self.assertEqual(assess(self.current, self.base, 5), frozenset())
        self.assertEqual(assess(Sample(5, 2, -5, .6), self.base, 5), frozenset())

    def test_no_witness_is_not_jump(self):
        self.assertEqual(assess(None, self.base, 5), {"no-witness"})
        self.assertEqual(assess(self.base, None, 6), {"unusable-context"})

    def test_coexistence_not_short_circuit(self):
        self.assertEqual(assess(Sample(5, 3, -6, .2), self.base, 5),
                         {"jump", "load-limit", "low-confidence"})

    def test_comparison_needs_same_adjacent_session(self):
        for prev in (None, replace(self.base, session="other"), replace(self.base, tick=3)):
            self.assertEqual(assess(Sample(5, 99, 6, .8), prev, 5),
                             {"jump-not-assessable", "load-limit"})

    def test_bad_values_and_context(self):
        self.assertEqual(assess(replace(self.current, position=float("nan")), self.base, 5),
                         {"invalid-value"})
        self.assertEqual(assess(replace(self.current, session="other"), self.base, 5),
                         {"unusable-context"})


if __name__ == "__main__":
    unittest.main(verbosity=2)
