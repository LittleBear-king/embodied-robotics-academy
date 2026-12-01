"""Paper-only prioritization and acceptance for an imaginary duck project."""
from dataclasses import dataclass
import unittest


PRIORITY = ("stop", "stand", "walk", "expression")
FROZEN = {"stop", "stand", "walk", "expression"}


@dataclass(frozen=True)
class Claim:
    feature: str
    scope: str
    verdict: str  # clear, fail


def audit(revision, records):
    relevant = [r for r in records if r.scope == revision]
    deferred = tuple(sorted({r.feature for r in relevant if r.feature not in FROZEN}))
    prefix = []
    for feature in PRIORITY:
        rows = [r for r in relevant if r.feature == feature]
        if len(rows) != 1 or rows[0].verdict not in {"clear", "fail"}:
            return "paper-hold", feature, tuple(prefix), deferred
        if rows[0].verdict == "fail":
            return "paper-fail", feature, tuple(prefix), deferred
        prefix.append(feature)
    return "paper-complete", None, tuple(prefix), deferred


class Tests(unittest.TestCase):
    def setUp(self):
        self.complete = [Claim(f, "draft1", "clear") for f in PRIORITY]

    def test_complete_only_for_frozen_scope(self):
        self.assertEqual(audit("draft1", self.complete + [Claim("dance", "draft1", "clear")]),
                         ("paper-complete", None, PRIORITY, ("dance",)))

    def test_stop_failure_not_masked_by_expression(self):
        cards = self.complete.copy()
        cards[0] = Claim("stop", "draft1", "fail")
        self.assertEqual(audit("draft1", cards), ("paper-fail", "stop", (), ()))

    def test_walk_blocked_when_stand_unknown(self):
        cards = [r for r in self.complete if r.feature != "stand"]
        self.assertEqual(audit("draft1", cards), ("paper-hold", "stand", ("stop",), ()))

    def test_old_walk_claim_does_not_satisfy_new_scope(self):
        cards = [r for r in self.complete if r.feature != "walk"] + [Claim("walk", "draft0", "clear")]
        self.assertEqual(audit("draft1", cards), ("paper-hold", "walk", ("stop", "stand"), ()))

    def test_duplicate_is_gap_not_choice(self):
        self.assertEqual(audit("draft1", self.complete+[Claim("expression", "draft1", "fail")]),
                         ("paper-hold", "expression", PRIORITY[:3], ()))


if __name__ == "__main__":
    unittest.main(verbosity=2)
