"""Offline synthetic evidence-to-slide audit; never controls a device or publishes."""
from dataclasses import dataclass
import unittest


@dataclass(frozen=True)
class Claim:
    capability: str
    revision: str
    condition: str
    domain: str


@dataclass(frozen=True)
class Source:
    claim: Claim
    verdict: str  # attested only in the paper exercise; planned, unknown, failed


def curate(proposed, sources):
    if len(set(proposed)) != len(proposed):
        raise ValueError("duplicate demonstration claims")
    eligible, withheld = [], {}
    for claim in proposed:
        if claim.domain != "paper":
            withheld[claim] = "outside-demo-domain"
            continue
        evidence = [row for row in sources if row.claim == claim]
        if len(evidence) != 1:
            withheld[claim] = "missing-or-ambiguous"
        elif evidence[0].verdict != "attested":
            withheld[claim] = "not-attested"
        else:
            eligible.append(claim)
    return tuple(eligible), withheld


A = Claim("case-card", "r1", "ordinary", "paper")


class Tests(unittest.TestCase):
    def test_exact_case_only(self):
        self.assertEqual(curate([A], [Source(A, "attested")]), ((A,), {}))

    def test_condition_or_revision_expansion_withheld(self):
        for claim in (Claim("case-card", "r1", "stress", "paper"), Claim("case-card", "r2", "ordinary", "paper")):
            self.assertEqual(curate([claim], [Source(A, "attested")]),
                             ((), {claim: "missing-or-ambiguous"}))

    def test_unauthorized_domain_even_with_matching_card(self):
        claim = Claim("case-card", "r1", "ordinary", "actual")
        self.assertEqual(curate([claim], [Source(claim, "attested")]),
                         ((), {claim: "outside-demo-domain"}))

    def test_planned_and_conflict_not_promoted(self):
        for state in ("planned", "unknown", "failed"):
            self.assertEqual(curate([A], [Source(A, state)]), ((), {A: "not-attested"}))
        rows = [Source(A, "attested"), Source(A, "failed")]
        self.assertEqual(curate([A], rows), ((), {A: "missing-or-ambiguous"}))

    def test_withheld_claim_explicitly_delivered(self):
        extra = Claim("other-case", "r1", "ordinary", "paper")
        self.assertEqual(curate([A, extra], [Source(A, "attested")]),
                         ((A,), {extra: "missing-or-ambiguous"}))


if __name__ == "__main__":
    unittest.main(verbosity=2)
