"""Exact paper sampling windows; does not use timings from the host."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Point:
    scope: str
    index: int
    lo: int
    hi: int

    def __post_init__(self):
        if (not self.scope or any(type(x) is not int for x in (self.index, self.lo, self.hi))
                or self.index < 0 or self.lo > self.hi):
            raise ValueError("invalid associated paper window")


def _period(step):
    if type(step) is not int or step <= 0:
        raise ValueError("expected positive paper period")


def compare(scope, first, step, point):
    _period(step)
    if not scope or type(first) is not int:
        raise ValueError("invalid reference timeline")
    if point is None or point.scope != scope:
        return None
    reference = first + step * point.index
    return point.lo-reference, point.hi-reference


def spacing(scope, step, earlier, later):
    _period(step)
    if (not scope or earlier is None or later is None
            or earlier.scope != scope or later.scope != scope
            or earlier.index >= later.index):
        return None
    expected = step * (later.index - earlier.index)
    return later.lo - earlier.hi - expected, later.hi - earlier.lo - expected
