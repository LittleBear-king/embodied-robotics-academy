"""Frozen tuples for toy history; no access control or tamper-proof storage."""
from dataclasses import dataclass

@dataclass(frozen=True)
class Event:
    uid: str
    unit: str
    kind: str
    result: str
    parent: str
    reason: str

def append(prefix, new):
    if not new.uid or not new.unit:
        raise ValueError("missing identity")
    by_id={event.uid:event for event in prefix}
    if new.uid in by_id:
        if new == by_id[new.uid]:
            return prefix
        raise ValueError("conflicting replay")
    if new.kind == "first":
        if new.parent or any(e.unit==new.unit and e.kind=="first" for e in prefix):
            raise ValueError("invalid first")
    else:
        parent=by_id.get(new.parent)
        if (not parent or parent.unit!=new.unit
            or parent.kind not in ("first","retry")):
            raise ValueError("invalid parent")
    if new.kind in ("first","retry"):
        if new.result not in ("ok","fail","unknown") or new.reason:
            raise ValueError("invalid attempt")
    elif new.kind=="manual":
        if new.result or new.reason!="paper-review":
            raise ValueError("invalid review annotation")
    else:
        raise ValueError("invalid event kind")
    return prefix+(new,)

def report(history):
    """Input is a prefix built by append; values summarize evidence, not release."""
    first=[e for e in history if e.kind=="first"]
    attempts=[e for e in history if e.kind in ("first","retry")]
    return (len(first),sum(e.result=="ok" for e in first),len(attempts),
            sum(e.result=="ok" for e in attempts),sum(e.kind=="manual" for e in history))
