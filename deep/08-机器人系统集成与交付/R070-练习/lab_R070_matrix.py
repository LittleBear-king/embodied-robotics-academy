"""Inert typed classroom matrix. 'Injected' means a predetermined toy input."""
from dataclasses import dataclass, replace
import unittest


@dataclass(frozen=True)
class Fixture:
    label: str
    sample: int | None
    units_used: int
    observed: bool
    expected: str


FROZEN = (
    Fixture("normal", 3, 1, True, "ordinary"),
    Fixture("edge", 5, 1, True, "boundary"),
    Fixture("paper-injection", 8, 1, True, "out-of-range"),
    Fixture("over-budget", 3, 4, True, "budget-exceeded"),
    Fixture("witness-missing", 3, 1, False, "unobserved"),
)


def classify(f):
    if f.units_used < 0:
        raise ValueError("invalid fictitious budget")
    if not f.observed or f.sample is None:
        return "unobserved"
    if f.units_used > 3:
        return "budget-exceeded"
    if abs(f.sample) > 5:
        return "out-of-range"
    return "boundary" if abs(f.sample) == 5 else "ordinary"


def audit(rows, classifier=classify):
    locked = {f.label: f for f in FROZEN}
    required = set(locked)
    names = [f.label for f in rows]
    if set(names) != required or len(names) != len(required):
        raise ValueError("matrix is not complete")
    if any(f != locked[f.label] for f in rows):
        raise ValueError("frozen fixture or expectation changed")
    outcomes = ((f, classifier(f)) for f in rows)
    return {f.label: actual for f, actual in outcomes if actual != f.expected}


class Tests(unittest.TestCase):
    def test_five_independent_expected_categories(self):
        self.assertEqual(audit(FROZEN), {})
        self.assertEqual(len({classify(f) for f in FROZEN}), 5)

    def test_ordinary_only_does_not_hide_missing_cases(self):
        with self.assertRaises(ValueError):
            audit(FROZEN[:1])
        with self.assertRaises(ValueError):
            audit((*FROZEN, FROZEN[-1]))

    def test_altered_fixture_rejected_even_when_label_preserved(self):
        changed = replace(FROZEN[1], sample=3, expected="ordinary")
        with self.assertRaisesRegex(ValueError, "frozen fixture"):
            audit((FROZEN[0], changed, *FROZEN[2:]))

    def test_faulty_constant_is_caught(self):
        self.assertEqual(set(audit(FROZEN, lambda _: "ordinary")),
                         {"edge", "paper-injection", "over-budget", "witness-missing"})

    def test_observation_gate_first(self):
        self.assertEqual(classify(replace(FROZEN[-1], sample=99, units_used=9)), "unobserved")

    def test_exact_budget_and_negative_side(self):
        self.assertEqual(classify(Fixture("x", -5, 3, True, "boundary")), "boundary")
        with self.assertRaises(ValueError):
            classify(Fixture("x", 2, -1, True, "n/a"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
