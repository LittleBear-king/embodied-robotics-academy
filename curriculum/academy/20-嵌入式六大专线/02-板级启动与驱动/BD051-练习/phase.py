"""Pure conceptual edge labels and integer windows. No signal output."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Edge:
    direction: str
    role: str


def edge_pair(polarity, phase):
    if any(type(x) is not int or x not in (0, 1) for x in (polarity, phase)):
        raise ValueError("expected paper binary labels")
    directions = ("falling", "rising") if polarity else ("rising", "falling")
    roles = ("prepare", "sample") if phase else ("sample", "prepare")
    return tuple(Edge(a, b) for a, b in zip(directions, roles))


def unique_mode(polarity, direction):
    if polarity is None or direction is None:
        return None
    if direction not in ("rising", "falling"):
        raise ValueError("expected a direction label")
    return (polarity, 0 if edge_pair(polarity, 0)[0].direction == direction else 1)


def classify(stable, event, setup, hold):
    a, b = stable
    x, y = event
    if (any(type(t) is not int for t in (a, b, x, y, setup, hold))
            or a > b or x > y or setup < 0 or hold < 0):
        raise ValueError("expected ordered integer windows and nonnegative margins")
    lo, hi = a + setup, b - hold
    if lo <= x <= y <= hi:
        return "covered"
    if lo > hi or y < lo or x > hi:
        return "outside"
    return "undetermined"
