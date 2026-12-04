"""Pure frozen compatibility matrix for fictitious inventory cards."""
from dataclasses import dataclass

FIELDS=("board","part","role","profile")
APPROVED={("b1","p0","r0","c0"),("b1","p1","r0","c0"),("b2","p1","r1","c1")}
INCOMPATIBLE={("b2","p1","r0","c0")}

@dataclass(frozen=True)
class Card:
    field: str
    value: str
    unit: str
    revision: str

def assess(cards):
    facts={}
    for card in cards:
        if (card.unit,card.revision) != ("duck-paper","rev-pinned"):
            continue
        if card.field not in FIELDS or type(card.value) is not str or not card.value:
            return "invalid"
        if card.field in facts and facts[card.field] != card.value:
            return "invalid"
        facts[card.field]=card.value
    if len(facts) != len(FIELDS):
        return "pending"
    key=tuple(facts[field] for field in FIELDS)
    if key in INCOMPATIBLE:
        return "incompatible"
    return "review" if key in APPROVED else "unlisted"
