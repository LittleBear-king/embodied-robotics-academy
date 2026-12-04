"""Only compares fictional boot evidence; never runs or reads firmware."""
from dataclasses import dataclass

ROLES=(("rom","offered"),("loader","entered"),("loader","offered"),("app","entered"))

@dataclass(frozen=True)
class Event:
    run: str
    stage: str
    kind: str
    target: str
    tick: int

def audit(rows):
    seen={}
    for r in rows:
        if r.run!="cold-paper":
            continue
        key=(r.stage,r.kind)
        if key not in ROLES or not r.target or type(r.tick) is not int or r.tick<0:
            raise ValueError("invalid paper evidence")
        if key in seen and seen[key]!=r:
            raise ValueError("conflicting paper evidence")
        seen[key]=r
    r,l,p,a=(seen.get(key) for key in ROLES)
    def bound(offer,entry):
        return bool(offer and entry and offer.target==entry.target and offer.tick<entry.tick)
    return tuple(x is not None for x in (r,l,p,a))+(bound(r,l),bound(p,a))
