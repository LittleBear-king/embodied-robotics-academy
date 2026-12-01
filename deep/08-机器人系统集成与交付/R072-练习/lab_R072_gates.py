"""Classroom gate table; no CI, replay engine, simulation, or release."""
from dataclasses import dataclass, replace
import unittest

GATES = {
    "unit": "fraction-rule",
    "contract": "units-label",
    "replay": "ordered-symbols",
    "simulation": "paper-invariant",
}


@dataclass(frozen=True)
class Result:
    gate: str
    case: str
    revision: str
    status: str


def ledger(rows, revision):
    out = dict.fromkeys(GATES, "missing")
    for row in rows:
        if row.gate not in GATES or GATES[row.gate] != row.case:
            raise ValueError("invalid paper gate/case")
        if row.status not in ("pass", "fail", "blocked"):
            raise ValueError("invalid paper status")
        if row.revision != revision:
            continue
        if out[row.gate] != "missing":
            raise ValueError("same revision repeated")
        out[row.gate] = row.status
    return out


class Tests(unittest.TestCase):
    unit = Result("unit", "fraction-rule", "A", "pass")
    contract = Result("contract", "units-label", "A", "fail")
    replay = Result("replay", "ordered-symbols", "A", "blocked")
    sim = Result("simulation", "paper-invariant", "A", "pass")

    def test_unit_not_inherited(self):
        self.assertEqual(ledger([self.unit], "A"),
                         {"unit": "pass", "contract": "missing", "replay": "missing",
                          "simulation": "missing"})

    def test_failed_blocked_missing_distinct(self):
        self.assertEqual(ledger([self.unit, self.contract, self.replay], "A"),
                         {"unit": "pass", "contract": "fail", "replay": "blocked",
                          "simulation": "missing"})

    def test_later_gate_no_implication(self):
        self.assertEqual(ledger([self.sim, replace(self.unit, revision="B")], "A")["unit"],
                         "missing")

    def test_all_pass_only_four_gate_labels(self):
        rows = (self.unit, replace(self.contract, status="pass"),
                replace(self.replay, status="pass"), self.sim)
        self.assertEqual(ledger(rows, "A"), dict.fromkeys(GATES, "pass"))

    def test_bad_mapping_and_duplicate(self):
        for rows in ([replace(self.unit, gate="replay")], [self.unit, self.unit]):
            with self.assertRaises(ValueError):
                ledger(rows, "A")


if __name__ == "__main__":
    unittest.main(verbosity=2)
