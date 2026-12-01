"""Paper-only mapping of hypothetical evidence to hypothetical claims."""
from dataclasses import dataclass, replace
import sys
import unittest


@dataclass(frozen=True)
class Rule:
    claim: str
    stage: str
    needs: frozenset[str]


@dataclass(frozen=True)
class Card:
    stage: str
    model: str
    revision: str
    scope: frozenset[str]
    state: str


RULES = (
    Rule("model-transition", "simulation", frozenset({"guard", "reset", "trace"})),
    Rule("causal-audit", "replay", frozenset({"raw-stream", "origin-clock", "decision-log"})),
    Rule("interface-timing", "hil", frozenset({"declared-real-part", "peer-model", "clock-trace"})),
    Rule("defined-use", "operation", frozenset({"actual-configuration", "site-scope", "reviewed-record"})),
)
SIM = Card("simulation", "duck-x", "r2", RULES[0].needs, "observed")
REPLAY = Card("replay", "duck-x", "r2", RULES[1].needs, "observed")
HIL = Card("hil", "duck-x", "r2", RULES[2].needs, "planned")


def inspect(rule, card, model="duck-x", revision="r2"):
    reasons = []
    if rule.stage != card.stage:
        reasons.append("different-evidence-stage")
    if (model, revision) != (card.model, card.revision):
        reasons.append("different-artifact")
    if card.state != "observed":
        reasons.append("not-a-hypothetical-observation")
    reasons.extend(f"missing:{x}" for x in sorted(rule.needs - card.scope))
    return ("PAPER_ONLY_NO_RELEASE", tuple(reasons))


class Tests(unittest.TestCase):
    def test_simulation_qualified_only_for_its_paper_claim(self):
        self.assertEqual(inspect(RULES[0], SIM), ("PAPER_ONLY_NO_RELEASE", ()))
        self.assertIn("different-evidence-stage", inspect(RULES[3], SIM)[1])

    def test_replay_cannot_claim_virtual_or_real_closed_loop(self):
        self.assertEqual(inspect(RULES[1], REPLAY)[1], ())
        self.assertIn("different-evidence-stage", inspect(RULES[0], REPLAY)[1])
        self.assertIn("different-evidence-stage", inspect(RULES[2], REPLAY)[1])

    def test_plan_and_missing_clock_are_independent(self):
        card = replace(HIL, scope=HIL.scope-{"clock-trace"})
        self.assertEqual(inspect(RULES[2], card)[1],
                         ("not-a-hypothetical-observation", "missing:clock-trace"))

    def test_new_revision_does_not_inherit_old_evidence(self):
        self.assertEqual(inspect(RULES[0], SIM, revision="r3")[1], ("different-artifact",))

    def test_even_complete_operation_card_cannot_release(self):
        card = Card("operation", "duck-x", "r2", RULES[3].needs, "observed")
        self.assertEqual(inspect(RULES[3], card), ("PAPER_ONLY_NO_RELEASE", ()))


if __name__ == "__main__":
    if "--demo" in sys.argv:
        for rule, card in zip(RULES, (SIM, REPLAY, HIL, HIL)):
            print(rule.claim, inspect(rule, card))
    else:
        unittest.main()
