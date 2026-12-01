"""Check fictional release evidence only. No real approval, I/O, or equipment."""
from dataclasses import dataclass, replace
import sys
import unittest

KEYS = (
    "F051-purpose", "F052-coverage", "F053-retest", "F054-calibration",
    "F055-configuration", "F056-witness", "F057-genealogy",
    "F058-role-view", "F059-sorting",
)
RULE = "training-rule-6"
SUBJECT = "training-unit-A"
SCOPE = "offline-classroom-review"
ALLOWED = {"supported", "contradicted", "pending"}


@dataclass(frozen=True)
class Evidence:
    key: str
    subject: str = SUBJECT
    rule: str = RULE
    claim: str = "supported"
    source: str = ""
    scope: str = SCOPE


FULL = tuple(Evidence(key, source="fixed-simulated-observation-"+key) for key in KEYS)


def review(rows):
    groups = {key: [] for key in KEYS}
    block, pending = [], []
    for row in rows:
        if row.key not in groups:
            block.append(("unexpected-key", row.key))
        else:
            groups[row.key].append(row)
    for key, group in groups.items():
        if len(group) != 1:
            (block if group else pending).append(("duplicate" if group else "missing", key))
        for e in group:
            if e.subject != SUBJECT or e.rule != RULE or e.scope != SCOPE:
                block.append(("binding-or-scope", key))
            if e.claim == "contradicted":
                block.append(("contradicted", key))
            elif e.claim not in ALLOWED:
                block.append(("unknown-claim-encoding", key))
            elif e.claim == "pending" or not e.source:
                pending.append(("incomplete", key))
    state = ("training-block" if block else "training-pending" if pending
             else "training-evidence-complete-not-authorized")
    return state, tuple(block), tuple(pending)


class Test(unittest.TestCase):
    def test_complete_is_not_approval(self):
        self.assertEqual(review(FULL), ("training-evidence-complete-not-authorized", (), ()))

    def test_each_missing_gate_blocks_training_completion(self):
        for row in FULL:
            with self.subTest(gate=row.key):
                selected = tuple(x for x in FULL if x != row)
                self.assertEqual(review(selected), ("training-pending", (), (("missing", row.key),)))

    def test_contradiction_and_missing_coexist(self):
        changed = (replace(FULL[0], claim="contradicted"),)+FULL[2:]
        self.assertEqual(review(changed), ("training-block", (("contradicted", "F051-purpose"),),
                                           (("missing", "F052-coverage"),)))

    def test_wrong_unit_old_rule_and_scope_not_reusable(self):
        for change in ({"subject": "training-unit-B"}, {"rule": "training-rule-5"},
                       {"scope": "production"}):
            rows = FULL[:3]+(replace(FULL[3], **change),)+FULL[4:]
            self.assertEqual(review(rows), ("training-block", (("binding-or-scope", "F054-calibration"),), ()))

    def test_duplicates_and_unverified_claims_not_yielding_completion(self):
        self.assertEqual(review(FULL+(FULL[0],)), ("training-block", (("duplicate", "F051-purpose"),), ()))
        rows = FULL[:-1]+(replace(FULL[-1], source=""),)
        self.assertEqual(review(rows), ("training-pending", (), (("incomplete", "F059-sorting"),)))


if __name__ == "__main__":
    if sys.argv[1:] == ["--test"]:
        unittest.main(argv=[sys.argv[0]], verbosity=2)
    else:
        for name, rows in (("complete", FULL), ("missing", FULL[:-1]),
                           ("incorrect-binding", (replace(FULL[0], subject="training-unit-B"),)+FULL[1:])):
            print(name, review(rows))
