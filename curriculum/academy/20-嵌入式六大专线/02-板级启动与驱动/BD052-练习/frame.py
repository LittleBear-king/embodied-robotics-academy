"""Pure interval evidence over a fictional frame, no signals or devices."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Span:
    key: str
    start: int
    end: int
    active: bool

    def __post_init__(self):
        if (not self.key or type(self.active) is not bool
                or any(type(t) is not int for t in (self.start, self.end))
                or self.start >= self.end):
            raise ValueError("expected nonempty labeled half-open paper span")


def pair(key, start, end, evidence):
    if not key or any(type(t) is not int for t in (start, end)) or start >= end:
        raise ValueError("expected target and nonempty bridge")
    yes, no = [], []
    for row in evidence:
        if row.key == key:
            lo, hi = max(start, row.start), min(end, row.end)
            if lo < hi:
                (yes if row.active else no).append((lo, hi))
    if any(max(a, c) < min(b, d) for a, b in yes for c, d in no):
        return "conflict"
    if no:
        return "split"
    covered = start
    for lo, hi in sorted(yes):
        if lo > covered:
            break
        covered = max(covered, hi)
    return "same" if covered == end else "undetermined"
