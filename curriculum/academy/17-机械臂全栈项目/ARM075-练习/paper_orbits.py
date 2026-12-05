"""Fixed synthetic tray indices; no geometry, robot, trajectory or I/O."""
from itertools import product

STATES = tuple(product(range(4), repeat=2))


def shift(p, h):
    return tuple((v+h) % 4 for v in p)


def compress(labels, costs):
    if set(labels) != set(STATES) or set(costs) != set(STATES):
        raise ValueError("the whole fixed worksheet universe is required")
    if any(type(labels[p]) is not bool or type(costs[p]) is not int for p in STATES):
        raise ValueError("worksheet attributes must be typed")
    group = tuple(h for h in range(4)
                  if all((labels[p], costs[p]) == (labels[shift(p, h)], costs[shift(p, h)])
                         for p in STATES))
    parts = {}
    for p in STATES:
        orbit = frozenset(shift(p, h) for h in group)
        parts[min(orbit)] = orbit
    return group, parts
