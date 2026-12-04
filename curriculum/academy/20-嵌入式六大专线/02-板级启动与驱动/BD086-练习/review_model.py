"""Pure synthetic phase and resource review."""
from dataclasses import dataclass, fields
from itertools import combinations

@dataclass(frozen=True)
class Row:
    signal: str
    phase: str
    controller: str
    pin: int
    net: str
    function: str
    mode: str
    owner: str

def index(table):
    if type(table) is not tuple:
        raise ValueError("immutable tuple required")
    result = {}
    for row in table:
        if type(row) is not Row:
            raise ValueError("typed row required")
        for f in fields(Row):
            item = getattr(row, f.name)
            if f.name == "pin":
                if type(item) is not int or item not in (0, 1):
                    raise ValueError("illegal synthetic pin")
            elif type(item) is not str or not item:
                raise ValueError("missing text field")
        if row.phase not in ("work", "sleep") or row.controller not in ("stone", "cedar"):
            raise ValueError("outside phase or controller domain")
        if row.mode not in ("observe", "exclusive"):
            raise ValueError("outside electrical contract")
        k = (row.signal, row.phase)
        if k in result:
            raise ValueError("duplicate logical identity")
        result[k] = row
    return result

def review(old, new):
    prior, current = index(old), index(new)
    added = tuple(sorted(current.keys() - prior.keys()))
    removed = tuple(sorted(prior.keys() - current.keys()))
    changed = []
    for k in sorted(prior.keys() & current.keys()):
        cols = tuple(f.name for f in fields(Row)
                     if getattr(prior[k], f.name) != getattr(current[k], f.name))
        if cols:
            changed.append((k, cols))
    buckets = {}
    for k, row in sorted(current.items()):
        buckets.setdefault((row.phase, row.controller, row.pin), []).append(k)
    conflicts = []
    for keys in buckets.values():
        for a, b in combinations(keys, 2):
            left, right = current[a], current[b]
            if left.mode == "exclusive" or right.mode == "exclusive" or left.net != right.net:
                conflicts.append((a, b))
    return added, removed, tuple(changed), tuple(sorted(conflicts))
