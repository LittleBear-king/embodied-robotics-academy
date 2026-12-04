"""This module has no outputs to hardware or other execution state."""
from dataclasses import dataclass

FIELDS = ("board", "policy", "readable", "provenance", "scenario")
STATUSES = ("yes","no","unknown")

@dataclass(frozen=True)
class Card:
    candidate: str
    gate: str
    evidence: str

@dataclass(frozen=True)
class Report:
    result: str
    blockers: tuple
    missing: tuple

def assess(candidate, cards):
    if type(candidate) is not str or not candidate or type(cards) is not tuple:
        raise ValueError("candidate and immutable cards required")
    values = {}
    for card in cards:
        if (type(card) is not Card or card.candidate != candidate
                or card.gate not in FIELDS or type(card.evidence) is not str
                or card.evidence not in STATUSES or card.gate in values):
            raise ValueError("malformed, mixed or duplicate card")
        values[card.gate] = card.evidence
    blockers = tuple(name for name in FIELDS if values.get(name) == "no")
    missing = tuple(name for name in FIELDS if values.get(name, "unknown") == "unknown")
    result = "blocked" if blockers else ("pending" if missing else "ready_for_review")
    return Report(result, blockers, missing)
