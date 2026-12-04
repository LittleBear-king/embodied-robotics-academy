"""Paper review triage only. No action, I/O, scheduling or restore."""
from dataclasses import dataclass

NAMES=('scope','quiet','ownership','baseline','witness')

@dataclass(frozen=True)
class Evidence:
    target: str
    observed: str
    now: int
    deadline: int
    first_error: str
    gates: tuple


def decide(e):
    if (any(not isinstance(x,str) or not x for x in (e.target,e.observed,e.first_error))
            or any(type(x) is not int or x<0 for x in (e.now,e.deadline))
            or not isinstance(e.gates,tuple) or len(e.gates)!=len(NAMES)
            or any(x is not None and type(x) is not bool for x in e.gates)):
        raise ValueError("invalid fictional review card")
    if e.target!=e.observed:
        return 'unbound',(),(),e.first_error
    bad=tuple(name for name,value in zip(NAMES,e.gates) if value is False)
    missing=tuple(name for name,value in zip(NAMES,e.gates) if value is None)
    if e.now>e.deadline:
        label='deadline'
    elif bad:
        label='blocked'
    elif missing:
        label='pending-proof'
    else:
        label='review-ready'
    return label,bad,missing,e.first_error
