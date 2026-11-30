"""Synthetic qualification ledger for configuration-bound alternate parts."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Scope:
    revision: str
    position: str
    load: str


@dataclass(frozen=True)
class Candidate:
    identity: str
    factory: str
    interface: tuple
    cost: int


@dataclass(frozen=True)
class Evidence:
    supplier_identity: tuple
    scope: Scope
    outcome: str


acceptance = ("M3", "6mm", "left-index")
scope = Scope("D4", "ankle-lab", "bench-demo")
candidates = (
    Candidate("A", "site-1", acceptance, 5),
    Candidate("B", "site-2", acceptance, 3),
    Candidate("C", "site-3", ("M3", "6mm", "right-index"), 1),
)
ledger = (
    Evidence(("A", "site-1"), scope, "PASS"),
    Evidence(("B", "site-2"), Scope("D3", "ankle-lab", "bench-demo"), "PASS"),
    Evidence(("B", "site-old"), scope, "PASS"),
    Evidence(("C", "site-3"), scope, "PASS"),
)


def qualify(candidate, asked, history):
    if candidate.interface != acceptance:
        return "FAIL_INTERFACE"
    key = (candidate.identity, candidate.factory)
    outcomes = {r.outcome for r in history if r.supplier_identity == key and r.scope == asked}
    if outcomes == {"PASS"}:
        return "QUALIFIED"
    if outcomes == {"FAIL"}:
        return "FAILED_EVIDENCE"
    return "CONFLICT" if outcomes else "MISSING_EVIDENCE"


def prefer(catalog, requested, history):
    allowed = [c for c in catalog if qualify(c, requested, history) == "QUALIFIED"]
    return min(allowed, key=lambda c: (c.cost, c.identity), default=None)


assert [qualify(c, scope, ledger) for c in candidates] == [
    "QUALIFIED", "MISSING_EVIDENCE", "FAIL_INTERFACE"
]
assert prefer(candidates, scope, ledger).identity == "A"
print("PASS 1 | correct revision and site are required; cheapest interface mismatch rejected")

b = ("B", "site-2")
with_b = ledger + (Evidence(b, scope, "PASS"),)
assert prefer(candidates, scope, with_b).identity == "B"
conflict = with_b + (Evidence(b, scope, "FAIL"),)
assert qualify(candidates[1], scope, conflict) == "CONFLICT"
assert prefer(candidates, scope, conflict).identity == "A"
print("PASS 2 | new scoped evidence changes preference; contradiction blocks promotion")

field = Scope("D4", "ankle-lab", "field-load")
other_position = Scope("D4", "hip-lab", "bench-demo")
assert prefer(candidates, field, with_b) is None
assert prefer(candidates, other_position, with_b) is None
print("PASS 3 | lab scope is not field scope; source approval cannot leak to another installation")
