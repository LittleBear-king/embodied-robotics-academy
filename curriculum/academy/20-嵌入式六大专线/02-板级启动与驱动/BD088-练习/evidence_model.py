"""Scope-bound pure model for fabricated claim cards."""
from dataclasses import dataclass

LAYERS = ("silicon", "board", "config")
SCOPES = ("alpha", "beta")

@dataclass(frozen=True)
class Claim:
    reference: str
    scope: str
    layer: str
    supports: bool

def decide(target, records):
    if target not in SCOPES or type(records) is not tuple:
        raise ValueError("unknown scope or mutable collection")
    seen = {}
    collected = {layer:[set(),set()] for layer in LAYERS}
    for claim in records:
        if (type(claim) is not Claim or type(claim.reference) is not str or not claim.reference
                or claim.scope not in SCOPES or claim.layer not in LAYERS
                or type(claim.supports) is not bool):
            raise ValueError("bad claim")
        if claim.reference in seen and claim != seen[claim.reference]:
            raise ValueError("conflicting reference identity")
        seen[claim.reference] = claim
        if claim.scope == target:
            collected[claim.layer][int(claim.supports)].add(claim.reference)
    rows = []
    for layer, (negative, positive) in collected.items():
        if negative and positive:
            status = "conflict"
        elif negative:
            status = "excluded"
        elif positive:
            status = "supported"
        else:
            status = "unresolved"
        rows.append((layer, status, tuple(sorted(negative)), tuple(sorted(positive))))
    statuses = {r[1] for r in rows}
    overall = next(x for x in ("conflict","excluded","unresolved","supported") if x in statuses)
    return overall, tuple(rows)
