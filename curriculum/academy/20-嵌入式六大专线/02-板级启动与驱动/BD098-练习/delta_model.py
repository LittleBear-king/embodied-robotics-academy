"""Fictional relationship review, not wiring or control."""
from dataclasses import dataclass
from itertools import combinations

NAMES = ("a","b","c")
DOMAIN = tuple(combinations(NAMES,2))

@dataclass(frozen=True)
class Evidence:
    target: str
    edge: tuple
    mark: str

def edge_key(edge):
    if (type(edge) is not tuple or len(edge) != 2
            or any(x not in NAMES for x in edge) or edge[0] == edge[1]):
        raise ValueError("bad synthetic relation")
    return tuple(sorted(edge))

def compare(target, baseline, observations):
    if type(target) is not str or not target or type(baseline) is not tuple or type(observations) is not tuple:
        raise ValueError("invalid domain or immutable table required")
    expected = set()
    for raw in baseline:
        edge = edge_key(raw)
        if edge in expected:
            raise ValueError("baseline duplicate")
        expected.add(edge)
    seen = {}
    for row in observations:
        if (type(row) is not Evidence or row.target != target
                or row.mark not in ("present","absent","unresolved")):
            raise ValueError("invalid or mixed observation")
        key = edge_key(row.edge)
        if key in seen:
            raise ValueError("duplicate normalized evidence key")
        seen[key] = row.mark
    records = []
    for edge in DOMAIN:
        state = seen.get(edge,"unresolved")
        if state == "unresolved":
            result = "needs_evidence"
        elif (edge in expected) == (state == "present"):
            result = "agrees"
        else:
            result = "appears_added" if state == "present" else "appears_removed"
        records.append((edge,edge in expected,state,result))
    return tuple(records)
