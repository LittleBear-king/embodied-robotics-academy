"""Artificial cohort gates: no filesystem, service, network, or actuation."""
from dataclasses import dataclass
import unittest


@dataclass(frozen=True)
class PoseCard:
    member: str
    revision: str
    window: str
    verdict: str  # clean, poor, alarm


def gate(expected, revision, window, cards):
    if not expected:
        raise ValueError("cohort required")
    relevant = [c for c in cards if c.revision == revision and c.window == window]
    if any(c.member in expected and c.verdict == "alarm" for c in relevant):
        return "paper-stop"
    by_id = {}
    for c in relevant:
        if c.member not in expected or c.member in by_id:
            return "paper-hold"
        by_id[c.member] = c.verdict
    if set(by_id) != set(expected):
        return "paper-hold"
    return "paper-pass" if all(v == "clean" for v in by_id.values()) else "paper-hold"


class Tests(unittest.TestCase):
    def test_one_pass_does_not_unlock_three(self):
        a = PoseCard("a", "r1", "w1", "clean")
        self.assertEqual(gate({"a"}, "r1", "w1", [a]), "paper-pass")
        self.assertEqual(gate(set("abc"), "r1", "w1", [a]), "paper-hold")

    def test_mixed_context_cannot_fill_cohort(self):
        rows = [PoseCard("a", "r1", "w1", "clean"), PoseCard("b", "r0", "w1", "clean"),
                PoseCard("c", "r1", "w0", "clean")]
        self.assertEqual(gate(set("abc"), "r1", "w1", rows), "paper-hold")

    def test_duplicate_cannot_compensate_missing_member(self):
        card = PoseCard("a", "r1", "w1", "clean")
        self.assertEqual(gate(set("ab"), "r1", "w1", [card, card]), "paper-hold")

    def test_local_alarm_not_masked_by_large_clean_cohort(self):
        rows = [PoseCard(str(i), "r1", "w1", "clean") for i in range(100)]
        rows[4] = PoseCard("4", "r1", "w1", "alarm")
        self.assertEqual(gate({str(i) for i in range(100)}, "r1", "w1", rows), "paper-stop")

    def test_complete_mixed_ordinary_result_holds(self):
        rows = [PoseCard(c, "r1", "w1", "clean") for c in "abc"]
        self.assertEqual(gate(set("abc"), "r1", "w1", rows), "paper-pass")
        rows[-1] = PoseCard("c", "r1", "w1", "poor")
        self.assertEqual(gate(set("abc"), "r1", "w1", rows), "paper-hold")


if __name__ == "__main__":
    unittest.main(verbosity=2)
