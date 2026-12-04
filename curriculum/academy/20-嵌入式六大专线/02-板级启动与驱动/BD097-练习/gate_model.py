"""Synthetic dossier-only screen; energizing is always prohibited."""
from dataclasses import dataclass

GATES = ("identity","baseline","risk","plan","review")
STATES = ("verified","contrary","unresolved")

@dataclass(frozen=True)
class Card:
    target: str
    gate: str
    state: str

@dataclass(frozen=True)
class Decision:
    label: str
    blockers: tuple
    pending: tuple
    power_authority: str
    note: str

def decide(target, cards, note=""):
    if type(target) is not str or not target or type(cards) is not tuple or type(note) is not str:
        raise ValueError("invalid dossier format")
    classified = {}
    for card in cards:
        if (type(card) is not Card or card.target != target or card.gate not in GATES
                or card.state not in STATES or card.gate in classified):
            raise ValueError("invalid, ambiguous or wrong-scope card")
        classified[card.gate] = card.state
    blockers = tuple(g for g in GATES if classified.get(g) == "contrary")
    pending = tuple(g for g in GATES if classified.get(g,"unresolved") == "unresolved")
    label = "dossier_blocked" if blockers else ("dossier_pending" if pending else "submit_for_review")
    return Decision(label,blockers,pending,"prohibited",note)
