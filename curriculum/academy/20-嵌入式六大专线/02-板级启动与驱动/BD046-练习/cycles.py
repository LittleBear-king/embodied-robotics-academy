"""Fictional complete history, a selection mark, and consumer age."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Result:
    stream: str
    generation: int
    payload: int
    acquired_lo: int
    acquired_hi: int
    published: int

    def __post_init__(self):
        if not self.stream or type(self.generation) is not int or self.generation < 0:
            raise ValueError("expected a named stream and a valid generation")
        marks = self.acquired_lo, self.acquired_hi, self.published
        if any(type(mark) is not int for mark in marks) or not 0 <= marks[0] <= marks[1] <= marks[2]:
            raise ValueError("expected ordered, nonnegative paper marks")


def newest(history, stream, selection, covered):
    """Select one unique latest publication in a complete scoped history."""
    if covered is not True:
        return None
    rows = [row for row in history
            if row.stream == stream and row.published <= selection]
    if not rows:
        return None
    mark = max(row.published for row in rows)
    last = [row for row in rows if row.published == mark]
    if len(last) != 1:
        return None
    return last[0]


def age(row, consume, cap):
    if row is None or consume < row.published:
        return "unknown"
    if consume - row.acquired_lo <= cap:
        return "fresh"
    if consume - row.acquired_hi > cap:
        return "stale"
    return "ambiguous"
