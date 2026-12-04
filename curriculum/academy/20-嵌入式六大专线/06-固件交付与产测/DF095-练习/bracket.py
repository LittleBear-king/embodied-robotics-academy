"""Paper qualification only; never reads an instrument."""
from dataclasses import dataclass

SCOPE = ("paper","chain-one","check-a")
ROLES = ("before","subject","after")

@dataclass(frozen=True)
class Card:
    role: str
    tick: int
    error: int
    window: str
    chain: str
    reference: str

def review(cards):
    by_role = {}
    for c in cards:
        if (c.window,c.chain,c.reference) != SCOPE:
            continue
        if (c.role not in ROLES or type(c.tick) is not int or c.tick < 0
            or type(c.error) is not int):
            return "invalid"
        if c.role in by_role and c != by_role[c.role]:
            return "invalid"
        by_role[c.role] = c
    if len(by_role) != 3:
        return "pending"
    start,subject,end = (by_role[r] for r in ROLES)
    if not start.tick < subject.tick < end.tick:
        return "pending"
    if max(abs(start.error),abs(end.error)) > 1:
        return "chain-question"
    return "subject-within" if abs(subject.error) <= 2 else "subject-outside"
