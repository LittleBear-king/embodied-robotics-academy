"""Inert synthetic integer evolution. No simulation engine, data, or device."""
from dataclasses import dataclass, replace
from fractions import Fraction as F
from random import Random
import unittest


@dataclass(frozen=True)
class Cohort:
    seed: int
    model: str
    ids: tuple
    window: str


def check(c):
    if c.model != "paper-int-v1" or c.window != "segment-0" or not c.ids or len(set(c.ids)) != len(c.ids):
        raise ValueError("invalid fictional comparison scope")


def material(c):
    check(c)
    rng = Random(c.seed)
    return tuple((name, rng.randrange(-2, 3)) for name in c.ids)


def fake_result(cohort, bias=0):
    return {name: 2*x+bias for name, x in material(cohort)}


def compare(cohort_a, rows_a, cohort_b, rows_b):
    if cohort_a != cohort_b:
        raise ValueError("cohort scope mismatch")
    check(cohort_a)
    required = set(cohort_a.ids)
    if set(rows_a) != required or set(rows_b) != required:
        raise ValueError("incomplete matched cohort")
    differences = tuple(rows_b[k]-rows_a[k] for k in cohort_a.ids)
    return len(differences), F(sum(differences), len(differences)), max(map(abs, differences))


class Tests(unittest.TestCase):
    base = Cohort(3, "paper-int-v1", ("A", "B", "C", "D"), "segment-0")

    def test_replay_same_manifest(self):
        self.assertEqual(material(self.base), material(self.base))
        y = fake_result(self.base)
        self.assertEqual(compare(self.base, y, self.base, fake_result(self.base)), (4, 0, 0))

    def test_paired_effect(self):
        base = fake_result(self.base)
        self.assertEqual(compare(self.base, base, self.base, fake_result(self.base, 1)), (4, 1, 1))

    def test_mean_can_cancel(self):
        a = fake_result(self.base)
        b = a | {"A": a["A"]+3, "B": a["B"]-3}
        self.assertEqual(compare(self.base, a, self.base, b), (4, 0, 3))

    def test_missing_and_mismatch_not_silent(self):
        a = fake_result(self.base)
        for other in (replace(self.base, seed=4), replace(self.base, model="other"),
                      replace(self.base, window="other"), replace(self.base, ids=tuple(reversed(self.base.ids)))):
            with self.assertRaises(ValueError):
                compare(self.base, a, other, a)
        b = a.copy()
        del b["B"]
        with self.assertRaises(ValueError):
            compare(self.base, a, self.base, b)

    def test_independent_known_toy_values(self):
        self.assertEqual(material(self.base), (("A", -1), ("B", 2), ("C", 2), ("D", -1)))


if __name__ == "__main__":
    unittest.main(verbosity=2)
