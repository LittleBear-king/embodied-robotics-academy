"""Pure worksheet benchmark: canned records, labels, no I/O or planner."""
from collections import Counter
from dataclasses import dataclass
from itertools import product

SCENES = {"plain": frozenset(), "mark": frozenset({(2, 1)}),
          "wall": frozenset((2, y) for y in range(3))}
SEEDS, METHODS = (11, 29), ("A", "B")
STRAIGHT = tuple((x, 1) for x in range(5))
OUTSIDE = ((0, 1),) + tuple((x, 0) for x in range(5)) + ((4, 1),)
JUMP = ((0, 1), (4, 1))


@dataclass(frozen=True)
class Note:
    scene: str
    seed: int
    method: str
    cost: int
    route: tuple | None


DATA = (
    Note("plain", 11, "A", 2, STRAIGHT), Note("plain", 29, "A", 5, OUTSIDE),
    Note("mark", 11, "A", 4, STRAIGHT), Note("mark", 29, "A", 6, OUTSIDE),
    Note("wall", 11, "A", 5, None), Note("wall", 29, "A", 6, None),
    Note("plain", 11, "B", 4, STRAIGHT), Note("plain", 29, "B", 3, JUMP),
    Note("mark", 11, "B", 5, OUTSIDE), Note("mark", 29, "B", 2, None),
    Note("wall", 11, "B", 4, None), Note("wall", 29, "B", 5, None),
)


def valid(route, block):
    if len(route) < 2 or route[0] != (0, 1) or route[-1] != (4, 1):
        return False
    for p in route:
        if (type(p) is not tuple or len(p) != 2
                or any(type(t) is not int for t in p)):
            return False
        x, y = p
        if not (0 <= x < 5 and 0 <= y < 3 and p not in block):
            return False
    return all(abs(x-u)+abs(y-v) == 1
               for (x, y), (u, v) in zip(route, route[1:]))


def evaluate(notes, *, budget=5):
    if type(budget) is not int or budget < 0:
        raise ValueError("bad synthetic work budget")
    expected = set(product(SCENES, SEEDS, METHODS))
    records = {}
    for n in notes:
        k = (n.scene, n.seed, n.method)
        if (type(n.seed) is not int or k not in expected or k in records
                or type(n.cost) is not int or n.cost < 0
                or (n.route is not None and type(n.route) is not tuple)):
            raise ValueError("missing, repeated, or invalid worksheet cell")
        records[k] = n
    if set(records) != expected:
        raise ValueError("incomplete worksheet")
    result = {}
    for k in sorted(expected):
        n = records[k]
        if n.cost > budget:
            status = "timeout"
        elif n.route is None:
            status = "proved_blocked" if n.scene == "wall" else "unsupported_empty"
        else:
            status = "valid_path" if valid(n.route, SCENES[n.scene]) else "invalid_path"
        result[k] = status
    return result


def paired(result):
    useful = {"proved_blocked", "valid_path"}
    return Counter((result[s, k, "A"] in useful, result[s, k, "B"] in useful)
                   for s, k in product(SCENES, SEEDS))
