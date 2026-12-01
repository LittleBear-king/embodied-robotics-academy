"""Synthetic record journey only; no real rework, repairs, scrapping or release."""
from dataclasses import dataclass, replace
import sys
import unittest

SUBJECT, RULE = "training-part-X", "training-spec-3"
EXPECTED = {"rework": frozenset({"geometry", "identity"}),
            "repair": frozenset({"training-display-only"}),
            "scrap": frozenset()}


@dataclass(frozen=True)
class Packet:
    route: str
    history: tuple[str, ...] = ("original-difference", "paper-decision", "paper-action", "paper-recheck")
    subject: str = SUBJECT
    rule: str = RULE
    paper_authority: str | None = "training-checker"
    action_source: str | None = "fictional-action-witness"
    recheck_source: str | None = "fictional-independent-witness"
    checked: frozenset[str] = frozenset({"geometry", "identity"})
    recheck_outcome: str = "match"
    requested_exit: str = "archive-training-only"


def review(p):
    if p.route not in EXPECTED or p.subject != SUBJECT or p.rule != RULE:
        return "training-conflict-binding"
    if p.requested_exit != "archive-training-only":
        return "training-conflict-scope"
    if not p.paper_authority or not p.action_source:
        return "training-pending-paper-evidence"
    if p.route == "scrap":
        if p.history != ("original-difference", "paper-decision", "paper-archive") or p.checked:
            return "training-conflict-scrap-reentry"
        return "training-terminal-record-not-disposition"
    if p.history != ("original-difference", "paper-decision", "paper-action", "paper-recheck"):
        return "training-pending-paper-evidence"
    if not p.recheck_source or p.recheck_source == p.action_source:
        return "training-pending-independent-recheck"
    if p.recheck_outcome != "match":
        return "training-conflict-recheck"
    if p.checked != EXPECTED[p.route]:
        return "training-conflict-claims-dont-fit-route"
    return "training-rework-record-not-release" if p.route == "rework" else "training-limited-repair-record-not-release"


REWORK = Packet("rework")
REPAIR = Packet("repair", checked=EXPECTED["repair"])
SCRAP = Packet("scrap", history=("original-difference", "paper-decision", "paper-archive"),
               recheck_source=None, checked=frozenset())


class Test(unittest.TestCase):
    def test_three_routes_keep_distinct_end_states(self):
        self.assertEqual([review(p) for p in (REWORK, REPAIR, SCRAP)],
                         ["training-rework-record-not-release", "training-limited-repair-record-not-release",
                          "training-terminal-record-not-disposition"])

    def test_repair_cannot_substitute_for_origin_spec_claim(self):
        self.assertEqual(review(replace(REPAIR, checked=EXPECTED["rework"])), "training-conflict-claims-dont-fit-route")
        self.assertEqual(review(replace(REWORK, requested_exit="production-release")), "training-conflict-scope")

    def test_missing_independence_or_negative_recheck(self):
        self.assertEqual(review(replace(REWORK, recheck_source=REWORK.action_source)),
                         "training-pending-independent-recheck")
        self.assertEqual(review(replace(REWORK, recheck_outcome="conflict")), "training-conflict-recheck")
        self.assertEqual(review(replace(REWORK, paper_authority=None)), "training-pending-paper-evidence")

    def test_terminal_training_scrap_does_not_reenter(self):
        self.assertEqual(review(replace(SCRAP, history=REWORK.history)), "training-conflict-scrap-reentry")


if __name__ == "__main__":
    if sys.argv[1:] == ["--test"]:
        unittest.main(argv=[sys.argv[0]], verbosity=2)
    else:
        for p in (REWORK, REPAIR, SCRAP):
            print(p.route, review(p))
