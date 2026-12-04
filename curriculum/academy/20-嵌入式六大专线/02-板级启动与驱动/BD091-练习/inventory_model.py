"""Finite fictional BOM-to-resource model. Nothing is read or applied."""
from dataclasses import dataclass

PARTS = ("core", "support", "left", "right")
ASSEMBLY = "paper-A"
STATES = ("present", "unfitted", "unknown")
NEEDS = {"left": ("core", "support", "left"),
         "right": ("core", "support", "right")}
ROUTES = {"read": ("left", "right"), "show": ("left",)}

@dataclass(frozen=True)
class Part:
    assembly: str
    placement: str
    state: str

def rebuild(scope, parts):
    if scope != ASSEMBLY or type(parts) is not tuple:
        raise ValueError("one known synthetic assembly and immutable rows required")
    seen = {}
    for p in parts:
        if (type(p) is not Part or p.assembly != scope or p.placement not in PARTS
                or p.state not in STATES or p.placement in seen):
            raise ValueError("ambiguous or out-of-contract placement")
        seen[p.placement] = p.state
    path_rows = []
    for path, needs in NEEDS.items():
        absent = tuple(x for x in needs if seen.get(x) == "unfitted")
        unknown = tuple(x for x in needs if seen.get(x, "unknown") == "unknown")
        status = "excluded" if absent else ("unresolved" if unknown else "supported")
        path_rows.append((path, status, absent, unknown))
    by_path = {row[0]:row[1] for row in path_rows}
    interface_rows = []
    for interface, paths in ROUTES.items():
        good = tuple(p for p in paths if by_path[p] == "supported")
        pending = tuple(p for p in paths if by_path[p] == "unresolved")
        no = tuple(p for p in paths if by_path[p] == "excluded")
        status = "supported" if good else ("unresolved" if pending else "excluded")
        interface_rows.append((interface, status, good, no, pending))
    return tuple(path_rows), tuple(interface_rows)
