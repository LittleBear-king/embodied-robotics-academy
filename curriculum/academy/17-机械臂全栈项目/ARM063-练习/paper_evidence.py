"""Pure worksheet evidence labels. No signals, I/O, hardware or control."""
from dataclasses import dataclass
from fractions import Fraction as F


@dataclass(frozen=True)
class Review:
    attempt: str = "a"
    target: str = "card-a"
    era: int = 3
    phase: str = "closing"
    now: int = 10
    age: int = 2


@dataclass(frozen=True)
class Record:
    attempt: str
    target: str
    era: int
    phase: str
    at: int
    full: bool
    value: object


def qualified(c, row):
    return (row is not None and row.full is True and type(row.at) is int
            and type(row.era) is int and row.era == c.era
            and (row.attempt, row.target, row.phase) == (c.attempt, c.target, c.phase)
            and c.now-c.age <= row.at <= c.now)


def grade(c, current, gap, witness):
    if any(type(val) is not int for val in (c.now, c.era, c.age)):
        raise ValueError("integer worksheet clock required")
    if min(c.era, c.age) < 0:
        raise ValueError("negative era or age")

    def proxy(row, limit):
        if not qualified(c, row):
            return None
        v = row.value
        if (type(v) is not tuple or len(v) != 2
                or any(type(x) not in (int, F) for x in v)):
            return None
        observed, baseline = v
        if min(observed, baseline) < 0:
            return None
        return observed-baseline > limit

    existence = None
    if qualified(c, witness) and type(witness.value) is bool:
        existence = witness.value
    return proxy(current, 3), proxy(gap, 1), existence
