"""Paper-only fictional assembly evidence matrix. Does not release anything."""
from dataclasses import dataclass, replace
from fractions import Fraction as Q
import sys
import unittest


@dataclass(frozen=True)
class Requirement:
    key: str
    in_scope: bool
    metric: str
    minimum: Q


@dataclass(frozen=True)
class Observation:
    key: str
    build: str
    metric: str
    index: int
    value: Q | None
    withdrawn_at: int | None = None


REQS = (
    Requirement("mount-clearance", True, "mm", Q(1)),
    Requirement("cable-clearance", True, "mm", Q(2)),
    Requirement("shaft-clearance", True, "mm", Q(1)),
    Requirement("production-life", False, "cycles", Q(1_000_000)),
)
OBS = (
    Observation("mount-clearance", "paper-r1", "mm", 2, Q("3/2")),
    Observation("cable-clearance", "paper-r1", "mm", 3, Q("3/2")),
    Observation("shaft-clearance", "paper-r2", "mm", 3, Q(4)),
    Observation("production-life", "paper-r1", "cycles", 3, Q(1_100_000)),
)


def evaluate(reqs, rows, build, as_of):
    result = {}
    for r in reqs:
        if r.key in result:
            raise ValueError("duplicate requirement")
        if not r.in_scope:
            result[r.key] = ("outside-scope", ())
            continue
        valid = tuple(o for o in rows
                      if (o.key, o.build, o.metric) == (r.key, build, r.metric)
                      and o.index <= as_of and (o.withdrawn_at is None or as_of < o.withdrawn_at)
                      and o.value is not None)
        if not valid:
            result[r.key] = ("not-tested-for-scope", ())
        else:
            failures = tuple(sorted(o.index for o in valid if o.value < r.minimum))
            result[r.key] = ("observed-failure", failures) if failures else (
                "completed-paper-evidence", tuple(sorted(o.index for o in valid)))
    return "PAPER_ONLY_NO_RELEASE", result


class Tests(unittest.TestCase):
    def test_four_outcomes(self):
        scope, matrix = evaluate(REQS, OBS, "paper-r1", 3)
        self.assertEqual(scope, "PAPER_ONLY_NO_RELEASE")
        self.assertEqual(matrix, {
            "mount-clearance": ("completed-paper-evidence", (2,)),
            "cable-clearance": ("observed-failure", (3,)),
            "shaft-clearance": ("not-tested-for-scope", ()),
            "production-life": ("outside-scope", ()),
        })

    def test_withdrawal_is_temporal_and_not_an_inferred_failure(self):
        rows = (replace(OBS[0], withdrawn_at=4),)+OBS[1:]
        self.assertEqual(evaluate(REQS, rows, "paper-r1", 3)[1]["mount-clearance"][0],
                         "completed-paper-evidence")
        self.assertEqual(evaluate(REQS, rows, "paper-r1", 4)[1]["mount-clearance"][0],
                         "not-tested-for-scope")

    def test_latest_passing_row_does_not_wash_out_valid_failure(self):
        rows = OBS+(replace(OBS[1], index=4, value=Q(3)),)
        self.assertEqual(evaluate(REQS, rows, "paper-r1", 4)[1]["cable-clearance"],
                         ("observed-failure", (3,)))

    def test_future_wrong_metric_and_empty_value_not_counted(self):
        rows = (
            replace(OBS[2], build="paper-r1", index=4),
            replace(OBS[2], build="paper-r1", metric="cm"),
            replace(OBS[2], build="paper-r1", value=None),
        )
        self.assertEqual(evaluate(REQS, rows, "paper-r1", 3)[1]["shaft-clearance"],
                         ("not-tested-for-scope", ()))

    def test_closed_minimum_and_open_boundary_of_withdrawal(self):
        o = replace(OBS[0], value=Q(1), withdrawn_at=3)
        self.assertEqual(evaluate(REQS, (o,), "paper-r1", 2)[1]["mount-clearance"][0],
                         "completed-paper-evidence")
        self.assertEqual(evaluate(REQS, (o,), "paper-r1", 3)[1]["mount-clearance"][0],
                         "not-tested-for-scope")


if __name__ == "__main__":
    if "--demo" in sys.argv:
        for tick in (2, 3):
            print(tick, evaluate(REQS, OBS, "paper-r1", tick))
    else:
        unittest.main()
