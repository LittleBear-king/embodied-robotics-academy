"""Synthetic paper-review matrix only. No real permission or device interface."""
from dataclasses import dataclass, replace
import sys
import unittest


@dataclass(frozen=True)
class Rule:
    claim: str
    layer: str
    revision: str
    scope: str
    checkpoint: str


@dataclass(frozen=True)
class Evidence:
    id: str
    claim: str
    layer: str
    revision: str
    scope: str
    producer: str
    reviewer: str
    outcome: str
    current: bool = True


RULES = (
    Rule("R-1", "model", "A", "paper-fixture", "model-baseline"),
    Rule("R-1", "software", "A", "paper-fixture", "mock-baseline"),
    Rule("R-1", "target", "A", "paper-fixture", "offline-reference"),
    Rule("R-2", "field", "A", "paper-fixture", "no-field-in-course"),
)
MODEL = Evidence("E1", "R-1", "model", "A", "paper-fixture", "builder", "reviewer", "match")
SW = Evidence("E2", "R-1", "software", "A", "paper-fixture", "builder", "reviewer", "match")


def review(rules, receipts):
    if len({e.id for e in receipts}) != len(receipts):
        raise ValueError("ambiguous receipt identifier")
    if any(e.outcome not in ("match", "conflict", "inconclusive") for e in receipts):
        raise ValueError("unknown evidence outcome")
    out = []
    for r in rules:
        applicable = [e for e in receipts if
                      (e.claim, e.layer, e.revision, e.scope) ==
                      (r.claim, r.layer, r.revision, r.scope)
                      and e.current and e.producer and e.reviewer and e.reviewer != e.producer]
        using = [e.id for e in applicable]
        if any(e.outcome == "conflict" for e in applicable):
            state = "PAPER_CONFLICT"
        elif any(e.outcome == "inconclusive" for e in applicable):
            state = "PAPER_UNRESOLVED"
        elif any(e.outcome == "match" for e in applicable):
            state = "PAPER_EVIDENCE_PRESENT"
        else:
            state = "PAPER_MISSING"
        fallback = r.checkpoint if state != "PAPER_EVIDENCE_PRESENT" else None
        out.append((r.claim, r.layer, state, tuple(using), fallback, "NO_EXECUTION_PERMISSION"))
    return tuple(out)


class Checks(unittest.TestCase):
    def test_distinct_layers_same_claim(self):
        rows = review(RULES, (MODEL, SW))
        self.assertEqual([r[2] for r in rows], ["PAPER_EVIDENCE_PRESENT", "PAPER_EVIDENCE_PRESENT",
                                               "PAPER_MISSING", "PAPER_MISSING"])
        self.assertTrue(all(r[-1] == "NO_EXECUTION_PERMISSION" for r in rows))

    def test_many_lower_layer_cards_do_not_promote(self):
        rows = review(RULES, tuple(replace(MODEL, id=f"E{i}") for i in range(100)))
        self.assertEqual(rows[2][2:5], ("PAPER_MISSING", (), "offline-reference"))

    def test_valid_conflict_kept_beside_match(self):
        conflict = replace(SW, id="E3", outcome="conflict")
        self.assertEqual(review(RULES, (MODEL, SW, conflict))[1][2:5],
                         ("PAPER_CONFLICT", ("E2", "E3"), "mock-baseline"))

    def test_unresolved_is_not_green(self):
        r = replace(SW, id="E3", outcome="inconclusive")
        self.assertEqual(review(RULES, (SW, r))[1][2], "PAPER_UNRESOLVED")

    def test_context_currency_independence(self):
        for x in (replace(SW, revision="B"), replace(SW, scope="other"),
                  replace(SW, reviewer=SW.producer), replace(SW, current=False)):
            self.assertEqual(review(RULES, (x,))[1][2], "PAPER_MISSING")

    def test_duplicate_ids_are_not_more_evidence(self):
        with self.assertRaises(ValueError):
            review(RULES, (SW, replace(SW, outcome="conflict")))


def demo():
    for e in review(RULES, (MODEL, SW, replace(SW, id="E3", outcome="conflict"))):
        print(*e)
    print("SYNTHETIC MATRIX ONLY; callback and physical rollback are absent.")


if __name__ == "__main__":
    if sys.argv[1:] == ["--test"]:
        unittest.main(argv=[sys.argv[0]], verbosity=2)
    elif not sys.argv[1:]:
        demo()
    else:
        raise SystemExit("pass no arguments or --test")
