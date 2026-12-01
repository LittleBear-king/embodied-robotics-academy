"""Synthetic MES role views; not production authentication or security policy."""
from dataclasses import dataclass, replace
import sys
import unittest


@dataclass(frozen=True)
class Row:
    unit: str
    alias: str
    sequence: int
    stage: str
    result: str
    workstation: str
    private_note: str
    operator_fixture_id: str


STEPS = ("opened", "assembled", "observed")
ALIASES = {"u-training-11": "case-one", "u-training-84": "case-two"}
ROWS = tuple(
    Row(unit, alias, i, stage, "synthetic-match", "training-bench-2",
        "synthetic-example-note-never-export", "synthetic-operator-z")
    for unit, alias in ALIASES.items()
    for i, stage in enumerate(STEPS, 1)
)
SCHEMAS = {
    "course_reader": ("alias", "stage", "result"),
    "course_reviewer": ("alias", "sequence", "stage", "result", "workstation"),
}


def issues_for(rows):
    issues = []
    for alias in ALIASES.values():
        group = [r for r in rows if r.alias == alias]
        assertable = {r.unit for r in group}
        if len(assertable) > 1:
            issues.append((alias, "alias-collision"))
        states = sorted(r.sequence for r in group)
        if len(states) != len(set(states)):
            issues.append((alias, "duplicate-sequence"))
        if set(states) != {1, 2, 3}:
            issues.append((alias, "missing-or-unexpected-sequence"))
        if any(r.sequence not in range(1, 4) or STEPS[r.sequence-1] != r.stage for r in group):
            issues.append((alias, "stage-conflict"))
    for row in rows:
        if ALIASES.get(row.unit) != row.alias:
            issues.append(("mapping", "unit-alias-mismatch"))
    return tuple(dict.fromkeys(issues))


def export(role, rows=ROWS):
    schema = SCHEMAS.get(role)
    if schema is None:
        raise PermissionError("training role not recognized")
    issues = issues_for(rows)
    if issues:
        return "training-incomplete", (), issues if role == "course_reviewer" else ()
    ordered = sorted(rows, key=lambda r: (r.alias, r.sequence))
    return "training-projected", tuple({k: getattr(r, k) for k in schema} for r in ordered), ()


class Test(unittest.TestCase):
    def test_views_include_only_explicitly_permitted_fields(self):
        for role, fields in SCHEMAS.items():
            state, shown, issues = export(role)
            self.assertEqual((state, len(shown), issues), ("training-projected", 6, ()))
            self.assertEqual(set(shown[0]), set(fields))
            self.assertNotIn("synthetic-operator-z", repr(shown))
            self.assertNotIn("u-training-11", repr(shown))
        self.assertEqual(export("course_reader")[1][0],
                         {"alias": "case-one", "stage": "opened", "result": "synthetic-match"})

        self.assertEqual(export("course_reviewer")[1][0],
                         {"alias": "case-one", "sequence": 1, "stage": "opened",
                          "result": "synthetic-match", "workstation": "training-bench-2"})

    def test_unknown_role_has_no_data_even_with_error(self):
        with self.assertRaises(PermissionError):
            export("admin", ROWS[:1])

    def test_missing_row_not_equivalent_to_negative(self):
        reviewer = export("course_reviewer", ROWS[1:])
        self.assertEqual(reviewer, ("training-incomplete", (), (("case-one", "missing-or-unexpected-sequence"),)))
        self.assertEqual(export("course_reader", ROWS[1:]), ("training-incomplete", (), ()))

    def test_duplicate_sequence_and_alias_collision_are_distinct(self):
        self.assertEqual(issues_for(ROWS + (ROWS[0],)), (("case-one", "duplicate-sequence"),))
        mixed = ROWS[:3] + (replace(ROWS[3], alias="case-one"),) + ROWS[4:]
        self.assertIn(("case-one", "alias-collision"), issues_for(mixed))
        self.assertIn(("mapping", "unit-alias-mismatch"), issues_for(mixed))


if __name__ == "__main__":
    if sys.argv[1:] == ["--test"]:
        unittest.main(argv=[sys.argv[0]], verbosity=2)
    else:
        print("reader-first", export("course_reader")[1][0])
        print("reviewer-first", export("course_reviewer")[1][0])
        print("missing", export("course_reviewer", ROWS[1:]))
