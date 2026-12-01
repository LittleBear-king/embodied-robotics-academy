"""Synthetic triage only. No device or release decision."""
from dataclasses import dataclass
import unittest


@dataclass(frozen=True)
class Case:
    name: str
    person: int | None
    equipment: int | None
    task: int | None
    evidence: str


def prioritize(case):
    values = (case.person, case.equipment, case.task)
    if any(x is not None and (type(x) is not int or not 0 <= x <= 3) for x in values):
        raise ValueError("severity must be 0–3 or explicitly unknown")
    if case.evidence not in ("weak", "supported"):
        raise ValueError("invalid evidence label")
    if case.person is None or case.person >= 2:
        return "human-review"
    if None in values:
        return "resolve-unknown"
    if case.equipment >= 2 or case.task >= 2:
        return "targeted-offline"
    if case.evidence == "weak":
        return "collect-evidence"
    return "routine-offline"


class Tests(unittest.TestCase):
    def test_human_unknown_not_equipment_zero(self):
        self.assertEqual(prioritize(Case("A", None, 0, 0, "weak")), "human-review")
        self.assertEqual(prioritize(Case("B", 0, None, 0, "weak")), "resolve-unknown")

    def test_no_additive_score(self):
        self.assertEqual(prioritize(Case("A", 2, 0, 0, "supported")), "human-review")
        self.assertEqual(prioritize(Case("B", 0, 1, 1, "supported")), "routine-offline")

    def test_equipment_task_dimensions(self):
        self.assertEqual(prioritize(Case("A", 0, 2, 0, "weak")), "targeted-offline")
        self.assertEqual(prioritize(Case("B", 0, 0, 3, "supported")), "targeted-offline")

    def test_weak_same_severity(self):
        self.assertEqual(prioritize(Case("A", 0, 1, 1, "weak")), "collect-evidence")
        self.assertEqual(prioritize(Case("B", 0, 1, 1, "supported")), "routine-offline")

    def test_invalid(self):
        for case in (Case("N", 4, 0, 0, "weak"), Case("N", True, 0, 0, "weak"),
                     Case("N", 0, 0, 0, "guess")):
            with self.assertRaises(ValueError):
                prioritize(case)


if __name__ == "__main__":
    unittest.main(verbosity=2)
