"""Isolated paper packet check; it cannot populate field or release claims."""
from dataclasses import dataclass

STAGES=tuple(range(90,100))
RESULTS=("reviewed","unresolved","negative")

@dataclass(frozen=True)
class Card:
    stage: int
    unit: str
    trial: str
    witness: str
    result: str

@dataclass(frozen=True)
class Verdict:
    paper: str
    missing: tuple
    open_items: tuple
    negative: tuple
    physical_evidence: None = None
    production_approval: None = None

def assess(cards):
    selected={}
    witnesses=set()
    for r in cards:
        if (r.unit,r.trial)!=("paper-duck","capstone-a"):
            continue
        if r.stage not in STAGES or r.result not in RESULTS or not r.witness:
            raise ValueError("invalid paper card")
        if r.stage in selected:
            if selected[r.stage]!=r:
                raise ValueError("conflicting cards")
            continue
        if r.witness in witnesses:
            raise ValueError("one witness ID reused for different stages")
        witnesses.add(r.witness)
        selected[r.stage]=r
    missing=tuple(k for k in STAGES if k not in selected)
    open_items=tuple(k for k in STAGES if k in selected and selected[k].result=="unresolved")
    negative=tuple(k for k in STAGES if k in selected and selected[k].result=="negative")
    return Verdict("hold" if missing or open_items or negative else "packet-ready",
                   missing,open_items,negative)
