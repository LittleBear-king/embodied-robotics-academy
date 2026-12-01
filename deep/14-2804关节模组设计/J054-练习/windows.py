"""Only synthetic interval geometry. No timers, ADCs, or device access."""
from dataclasses import dataclass
from fractions import Fraction as F


@dataclass(frozen=True)
class Event:
    identity: str
    period_ticks: int
    condition_ticks: int


def bounds(event, *, identity, plateau, edge_guard=6, span=4, jitter=2):
    vals = (event.period_ticks, event.condition_ticks, edge_guard, span, jitter)
    if (not identity or event.identity != identity or any(type(x) is not int for x in vals)
            or event.period_ticks <= 0 or not 0 <= event.condition_ticks <= event.period_ticks
            or edge_guard < 0 or span <= 0 or jitter < 0):
        raise ValueError("invalid fictional timing contract")
    k, n = event.condition_ticks, event.period_ticks
    if plateau == "H":
        start, stop = 0, k
    elif plateau == "L":
        start, stop = k, n
    else:
        raise ValueError("unknown fictional plateau")
    left = start + edge_guard + jitter
    right = stop - edge_guard - jitter - span
    return (left, right) if left <= right else None


def eligible(candidate, required_windows):
    return bool(required_windows) and all(
        w is not None and w[0] <= candidate <= w[1] for w in required_windows)


if __name__ == "__main__":
    print("SYNTHETIC TICK GEOMETRY ONLY")
    for p in (0, 10, 20, 50, 80, 90, 100):
        e = Event("paper", 100, p)
        hs = bounds(e, identity="paper", plateau="H")
        ls = bounds(e, identity="paper", plateau="L")
        print("fraction", F(p, 100), "H", hs, "L", ls)
