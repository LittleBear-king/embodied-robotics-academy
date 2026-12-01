"""Synthetic paperwork arbitration. Output is never an executable command."""
from dataclasses import dataclass, replace
import unittest


@dataclass(frozen=True)
class Inputs:
    protection: str
    task: str
    policy: str
    controller: str


def decide(row):
    if row.protection != "clear-paper":
        return "hold-protection", None
    if row.task not in {"compare-a", "compare-b"}:
        return "hold-task", None
    desired = row.task[-1]
    if row.policy != desired:
        return "hold-policy", None
    if row.controller != f"in-window-{desired}":
        return "hold-model", None
    return "paper-review", f"review-{desired}"


BASE = Inputs("clear-paper", "compare-a", "a", "in-window-a")


class Tests(unittest.TestCase):
    def test_full_candidates_no_action(self):
        self.assertEqual(decide(BASE), ("paper-review", "review-a"))
        self.assertEqual(decide(Inputs("clear-paper", "compare-b", "b", "in-window-b")),
                         ("paper-review", "review-b"))

    def test_protection_overrides_positive_or_invalid_lower_layers(self):
        for protection in ("alarm-paper", "unknown"):
            self.assertEqual(decide(replace(BASE, protection=protection)), ("hold-protection", None))
            self.assertEqual(decide(Inputs(protection, "bad", "x", "bad")), ("hold-protection", None))

    def test_lower_cannot_invent_task(self):
        self.assertEqual(decide(replace(BASE, task="none")), ("hold-task", None))

    def test_other_policy_even_if_controller_agrees(self):
        self.assertEqual(decide(replace(BASE, policy="b", controller="in-window-b")),
                         ("hold-policy", None))

    def test_model_independent_even_with_matching_task_policy(self):
        for model in ("unknown", "in-window-b", "out-of-window-a"):
            self.assertEqual(decide(replace(BASE, controller=model)), ("hold-model", None))


if __name__ == "__main__":
    unittest.main(verbosity=2)
