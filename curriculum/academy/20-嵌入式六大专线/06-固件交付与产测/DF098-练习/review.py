"""Fictional meeting packet views, not an approval or remediation tool."""
from dataclasses import dataclass

@dataclass(frozen=True)
class Risk:
    key: str
    blocking: bool
    state: str
    owner: str
    due: int
    closure_witness: str | None

def summarize(cards, cut):
    """Only a symbolic closure-witness binding to a risk key is modeled."""
    if type(cut) is not int or cut < 0:
        raise ValueError("invalid cut")
    ids=set()
    blockers,overdue,unsupported,remaining=[],[],[],[]
    for r in cards:
        if (not r.key or r.key in ids or not r.owner
            or type(r.blocking) is not bool or type(r.due) is not int or r.due < 0
            or r.state not in ("open","closed")):
            raise ValueError("invalid row")
        ids.add(r.key)
        supported=r.state=="closed" and r.closure_witness==r.key
        if supported:
            continue
        remaining.append(r.key)
        if r.blocking:
            blockers.append(r.key)
        if r.due < cut:
            overdue.append(r.key)
        if r.state=="closed":
            unsupported.append(r.key)
    return tuple(tuple(sorted(values)) for values in
                 (blockers,overdue,unsupported,remaining))
