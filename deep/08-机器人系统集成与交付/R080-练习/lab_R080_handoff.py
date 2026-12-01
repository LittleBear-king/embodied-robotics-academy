"""Offline synthetic blind handoff: stop at the first unmet paper dependency."""
from dataclasses import dataclass
import unittest


ORDER = ("scope", "identity", "observation", "decision", "owner")


@dataclass(frozen=True)
class Note:
    case: str
    stage: str
    label: str


def walk(case, notes):
    relevant = [n for n in notes if n.case == case]
    visited = []
    for stage in ORDER:
        current = [n for n in relevant if n.stage == stage]
        if len(current) != 1 or current[0].label not in {"attested", "blocked"}:
            return "gap", stage, tuple(visited)
        if current[0].label == "blocked":
            return "stop", stage, tuple(visited)
        visited.append(stage)
    return "paper-complete", None, tuple(visited)


class Tests(unittest.TestCase):
    def setUp(self):
        self.cards = [Note("toy", step, "attested") for step in ORDER]

    def test_complete_not_action(self):
        self.assertEqual(walk("toy", self.cards), ("paper-complete", None, ORDER))

    def test_first_of_multiple_gaps(self):
        rows = [self.cards[0], self.cards[2]]
        self.assertEqual(walk("toy", rows), ("gap", "identity", ("scope",)))

    def test_foreign_observation_does_not_fill(self):
        rows = self.cards[:2] + [Note("other", "observation", "attested")] + self.cards[3:]
        self.assertEqual(walk("toy", rows), ("gap", "observation", ORDER[:2]))

    def test_conflict_and_stop_are_distinct(self):
        blocked = Note("toy", "decision", "blocked")
        self.assertEqual(walk("toy", self.cards[:3]+[blocked]),
                         ("stop", "decision", ORDER[:3]))
        self.assertEqual(walk("toy", self.cards+[blocked]),
                         ("gap", "decision", ORDER[:3]))

    def test_shuffled_evidence_not_reordered_dependencies(self):
        rows = [n for n in self.cards[::-1] if n.stage != "scope"]
        self.assertEqual(walk("toy", rows), ("gap", "scope", ()))


if __name__ == "__main__":
    unittest.main(verbosity=2)
