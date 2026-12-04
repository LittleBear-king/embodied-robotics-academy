"""Synthetic single-view teaching example, not a privacy guarantee or publisher."""
from collections import Counter
from dataclasses import dataclass

BUCKETS = ("usual", "alert", "unseen")


@dataclass(frozen=True)
class Record:
    key: str
    state: str


def label(x):
    return type(x) is str and bool(x) and x == x.strip()


def draft(planned, observed, floor):
    if type(floor) is not int or floor < 1:
        raise ValueError("invalid synthetic disclosure floor")
    scope = set(planned)
    if (len(scope) != len(planned) or not scope or
            any(not label(k) for k in planned)):
        raise ValueError("invalid planned synthetic cohort")
    seen = {}
    for r in observed:
        if (not isinstance(r, Record) or not label(r.key) or r.key not in scope
                or r.key in seen or r.state not in BUCKETS[:2]):
            raise ValueError("invalid or duplicate synthetic receipt")
        seen[r.key] = r.state
    counts = Counter(seen.values())
    counts["unseen"] = len(scope) - len(seen)
    if any(counts[b] < floor for b in BUCKETS):
        return "suppressed", ()
    return "candidate", tuple((b, counts[b]) for b in BUCKETS)
