"""Fictional pilot coverage bill, no production commands, identities or I/O."""
from collections import Counter
from dataclasses import dataclass, replace
from itertools import product
import sys
import unittest

TEAMS = ("training-shift-A", "training-shift-B")
LOTS = ("sim-lot-cold", "sim-lot-warm")
MODES = ("nominal", "boundary")
REQUIRED = tuple(product(TEAMS, LOTS, MODES))


@dataclass(frozen=True)
class Case:
    id: str
    shift: str
    lot: str
    mode: str
    status: str = "planned"


PLAN = tuple(Case(f"training-{i}", *combo) for i, combo in enumerate(REQUIRED, 1))


def audit(cases):
    ids = Counter(c.id for c in cases)
    assigned, observed, unknown, unexpected = set(), set(), set(), set()
    for c in cases:
        key = (c.shift, c.lot, c.mode)
        if key not in REQUIRED:
            unexpected.add(key)
        elif ids[c.id] == 1 and c.status in {"planned", "observed", "not-observed"}:
            assigned.add(key)
            if c.status == "observed":
                observed.add(key)
            elif c.status == "not-observed":
                unknown.add(key)
    def ordered(g):
        return tuple(k for k in REQUIRED if k in g)
    return {
        "missing_plan": ordered(set(REQUIRED)-assigned),
        "observed_coverage": ordered(observed),
        "not_observed": ordered(unknown),
        "duplicate_ids": tuple(sorted(k for k, n in ids.items() if n > 1)),
        "outside_scope": tuple(sorted(unexpected)),
        "training_only_no_qualification": True,
    }


class Test(unittest.TestCase):
    def test_factorial_planning_not_observed_representation(self):
        self.assertEqual(len(REQUIRED), 8)
        self.assertEqual(audit(PLAN)["missing_plan"], ())
        self.assertEqual(audit(PLAN)["observed_coverage"], ())
        self.assertTrue(audit(PLAN)["training_only_no_qualification"])

    def test_all_marginals_present_but_one_interaction_omitted(self):
        smaller = PLAN[:-1]
        self.assertEqual({c.shift for c in smaller}, set(TEAMS))
        self.assertEqual({c.lot for c in smaller}, set(LOTS))
        self.assertEqual({c.mode for c in smaller}, set(MODES))
        self.assertEqual(audit(smaller)["missing_plan"], ((TEAMS[1], LOTS[1], MODES[1]),))

    def test_duplicate_identity_never_creates_an_observation(self):
        attempted = (replace(PLAN[0], status="observed"),)+PLAN
        result = audit(attempted)
        self.assertEqual(result["duplicate_ids"], ("training-1",))
        self.assertEqual(result["observed_coverage"], ())
        self.assertEqual(result["missing_plan"], (REQUIRED[0],))

    def test_missing_observation_differs_from_testing_exit_and_scope(self):
        rows = (replace(PLAN[0], status="observed"), replace(PLAN[1], status="not-observed")) + PLAN[2:]
        outside = Case("unplanned", TEAMS[0], "other-lot", MODES[0], "observed")
        output = audit(rows+(outside,))
        self.assertEqual(output["missing_plan"], ())
        self.assertEqual(output["observed_coverage"], (REQUIRED[0],))
        self.assertEqual(output["not_observed"], (REQUIRED[1],))
        self.assertEqual(output["outside_scope"], ((TEAMS[0], "other-lot", MODES[0]),))


if __name__ == "__main__":
    if sys.argv[1:] == ["--test"]:
        unittest.main(argv=[sys.argv[0]], verbosity=2)
    else:
        print("balanced paper plan", audit(PLAN))
        print("all marginals present, boundary combination absent", audit(PLAN[:-1]))
        print("observed and not observed",
              audit((replace(PLAN[0], status="observed"), replace(PLAN[1], status="not-observed"))+PLAN[2:]))
