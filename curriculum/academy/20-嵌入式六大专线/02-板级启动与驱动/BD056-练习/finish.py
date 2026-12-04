"""Fictional completion stamps. No resource, driver or timing side effects."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Stamp:
    key: str
    lo: int
    hi: int

    def __post_init__(self):
        if (not self.key or type(self.lo) is not int or type(self.hi) is not int
                or not 0 <= self.lo <= self.hi):
            raise ValueError("expected a scoped, ordered paper interval")


def verdict(key, moved, bus, deadline):
    if not key or type(deadline) is not int or deadline < 0:
        raise ValueError("expected target key and nonnegative paper deadline")
    if moved is None or bus is None or moved.key != key or bus.key != key:
        return "unresolved"
    if moved.lo > bus.hi:
        return "conflict"
    if bus.lo > deadline:
        return "late"
    if moved.hi <= bus.lo and bus.hi <= deadline:
        return "closed"
    return "unresolved"
