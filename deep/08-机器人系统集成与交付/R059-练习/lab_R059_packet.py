"""Toy trace only: identify the first contractual disagreement."""
from dataclasses import dataclass, replace
import unittest

PATH = ("request", "normalize", "preview")
KEY = ("paper-duck", "exercise", 3)


@dataclass(frozen=True)
class Row:
    stage: str
    key: tuple
    observed: int


def review(expected, rows):
    if tuple(expected) != PATH:
        raise ValueError("contract path must be explicit")
    by_stage = {}
    for row in rows:
        if row.stage not in PATH or row.stage in by_stage:
            raise ValueError("unknown or duplicate stage")
        by_stage[row.stage] = row
    for stage in PATH:
        if stage not in by_stage:
            return stage, "missing", None
        row = by_stage[stage]
        if row.key != KEY:
            return stage, "foreign", None
        if row.observed != expected[stage]:
            return stage, "value", (expected[stage], row.observed)
    return None, "match", None


class Tests(unittest.TestCase):
    expected = dict(zip(PATH, (8, 4, 5)))
    toy = [Row("request", KEY, 8), Row("normalize", KEY, 8), Row("preview", KEY, 9)]

    def test_first_not_largest(self):
        self.assertEqual(review(self.expected, [*self.toy[:2], replace(self.toy[2], observed=29)]),
                         ("normalize", "value", (4, 8)))

    def test_trim_downstream_preserves_same_witness(self):
        expected = ("normalize", "value", (4, 8))
        self.assertEqual(review(self.expected, self.toy), expected)
        self.assertEqual(review(self.expected, reversed(self.toy[:2])), expected)

    def test_trim_prefix_changes_claim(self):
        self.assertEqual(review(self.expected, self.toy[1:]), ("request", "missing", None))

    def test_foreign_context_is_not_value_mismatch(self):
        rows = [self.toy[0], replace(self.toy[1], key=("paper-duck", "other", 3))]
        self.assertEqual(review(self.expected, rows), ("normalize", "foreign", None))

    def test_valid_and_duplicate(self):
        self.assertEqual(review(self.expected, [Row(s, KEY, self.expected[s]) for s in PATH]),
                         (None, "match", None))
        with self.assertRaisesRegex(ValueError, "duplicate"):
            review(self.expected, [self.toy[0], self.toy[0]])


if __name__ == "__main__":
    unittest.main(verbosity=2)
