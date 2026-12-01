"""Harmless pure functions for an independent synthetic regression fixture."""
from dataclasses import dataclass
from fractions import Fraction
import unittest


@dataclass(frozen=True)
class Fixture:
    input_cells: int
    scale: int
    w_normalize: Fraction
    w_preview: Fraction


CASES = (
    Fixture(8, 2, Fraction(4), Fraction(5)),
    Fixture(6, 2, Fraction(3), Fraction(4)),
    Fixture(7, 2, Fraction(7, 2), Fraction(9, 2)),
    Fixture(9, 3, Fraction(3), Fraction(4)),
)


def old(input_cells, scale):
    return Fraction(input_cells), Fraction(input_cells + 1)


def candidate(input_cells, scale):
    if input_cells < 0 or scale <= 0:
        raise ValueError("nonnegative count and positive scale required")
    result = Fraction(input_cells, scale)
    return result, result + 1


def masked(input_cells, scale):
    return Fraction(input_cells), Fraction(input_cells, scale) + 1


def disagreements(implementation, fixture):
    actual = implementation(fixture.input_cells, fixture.scale)
    if not isinstance(actual, tuple) or len(actual) != 2:
        raise ValueError("expected two stage results")
    expected = (fixture.w_normalize, fixture.w_preview)
    return tuple(stage for stage, got, want in zip(("normalize", "preview"), actual, expected)
                 if got != want)


class Tests(unittest.TestCase):
    def test_old_is_red(self):
        self.assertEqual(disagreements(old, CASES[0]), ("normalize", "preview"))

    def test_green_with_independent_known_answers(self):
        for f in CASES:
            with self.subTest(f=f):
                self.assertEqual(disagreements(candidate, f), ())

    def test_output_masking_not_green(self):
        self.assertEqual(disagreements(masked, CASES[0]), ("normalize",))

    def test_hardcoded_answer_does_not_generalize(self):
        hardcoded = lambda *_: (Fraction(4), Fraction(5))
        self.assertEqual(disagreements(hardcoded, CASES[0]), ())
        self.assertEqual(disagreements(hardcoded, CASES[1]), ("normalize", "preview"))

    def test_missing_stage_cannot_be_silently_dropped(self):
        with self.assertRaisesRegex(ValueError, "two stage"):
            disagreements(lambda *_: (Fraction(4),), CASES[0])

    def test_negative_contract(self):
        for x, s in [(1, 0), (3, -2), (-1, 2)]:
            with self.assertRaises(ValueError):
                candidate(x, s)


if __name__ == "__main__":
    unittest.main(verbosity=2)
