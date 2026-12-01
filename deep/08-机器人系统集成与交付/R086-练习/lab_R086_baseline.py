"""Purely fictional metric cards; no profiling, simulation, or device use."""
from dataclasses import dataclass, replace
import unittest


@dataclass(frozen=True)
class Work:
    name: str
    revision: str
    operations: int
    window: int


@dataclass(frozen=True)
class Card:
    source: str
    work: Work
    values: tuple | None  # fictional latency marks in stable sample order


def evaluate(reference, card):
    if reference != card.work:
        return "work-mismatch", None
    if card.source == "paper-device-plan":
        return ("planned-only", None) if card.values is None else ("wrong-provenance", None)
    if card.source not in {"paper-offline", "paper-sim-story"}:
        return "unknown-provenance", None
    if (card.values is None or len(card.values) != reference.operations
            or not card.values or any(x < 0 for x in card.values)):
        return "sample-incomplete", None
    peak = max(card.values)
    over = sum(x > reference.window for x in card.values)
    return "paper-baseline", (peak, over, len(card.values))


WORK = Work("toy-a", "r1", 4, 6)


class Tests(unittest.TestCase):
    def test_same_work_different_paper_domains(self):
        self.assertEqual(evaluate(WORK, Card("paper-offline", WORK, (4, 6, 5, 6))),
                         ("paper-baseline", (6, 0, 4)))
        self.assertEqual(evaluate(WORK, Card("paper-sim-story", WORK, (3, 5, 8, 5))),
                         ("paper-baseline", (8, 1, 4)))

    def test_changed_work_never_compared(self):
        for updates in ({"operations": 3}, {"revision": "r0"}, {"window": 7}):
            card = Card("paper-offline", replace(WORK, **updates), (4, 6, 5, 6))
            self.assertEqual(evaluate(WORK, card), ("work-mismatch", None))

    def test_planned_hardware_is_not_measured_data(self):
        self.assertEqual(evaluate(WORK, Card("paper-device-plan", WORK, None)), ("planned-only", None))
        self.assertEqual(evaluate(WORK, Card("paper-device-plan", WORK, (4, 6, 5, 6))),
                         ("wrong-provenance", None))

    def test_short_or_invalid_sample(self):
        for values in ((4, 6, 5), (4, -1, 5, 6), None):
            self.assertEqual(evaluate(WORK, Card("paper-offline", WORK, values)),
                             ("sample-incomplete", None))

    def test_equal_mean_different_peak(self):
        left, right = (4, 6, 5, 5), (3, 8, 4, 5)
        self.assertEqual(sum(left), sum(right))
        a = evaluate(WORK, Card("paper-offline", WORK, left))[1]
        b = evaluate(WORK, Card("paper-offline", WORK, right))[1]
        self.assertEqual((a, b), ((6, 0, 4), (8, 1, 4)))


if __name__ == "__main__":
    unittest.main(verbosity=2)
