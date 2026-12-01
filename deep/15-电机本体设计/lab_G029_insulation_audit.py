"""Inert synthetic barrier/evidence graph. No electrical quantities or devices."""
from collections import defaultdict
from dataclasses import dataclass, replace


@dataclass(frozen=True)
class Link:
    a: str
    b: str
    tag: str
    mode: str
    groups: tuple


GRAPH = (
    Link("turn_A", "turn_B", "turn enamel pair", "solid", ("abrasion",)),
    Link("turn_A", "slot_surface", "conductor coating", "solid", ("abrasion",)),
    Link("slot_surface", "steel", "slot liner", "solid", ("abrasion",)),
    Link("steel", "housing", "common body", "continuity", ()),
    Link("turn_A", "lead", "one winding path", "continuity", ()),
    Link("lead", "cover", "lead sleeve", "solid", ("lead wear",)),
    Link("cover", "housing", "end surface", "surface", ("wet film",)),
    Link("lead", "housing", "direct air gap", "air", ("air obstruction",)),
)

SCENARIOS = {
    "reference dry": {},
    "wet": {"wet film": "uncertain"},
    "unverified assembly": {"abrasion": "missing"},
    "coupled damage": {"abrasion": "removed"},
    "two independent end changes": {"lead wear": "removed", "wet film": "removed"},
}
CHOICES = {"reviewable", "uncertain", "missing", "direct"}


def paths(graph, src, dst):
    keys, net = set(), defaultdict(list)
    for link in graph:
        if link.a == link.b or link.tag in keys:
            raise ValueError("self link or duplicate record identity")
        if link.mode not in ("solid", "air", "surface", "continuity"):
            raise ValueError("undefined barrier type")
        keys.add(link.tag)
        net[link.a].append((link.b, link))
        net[link.b].append((link.a, link))
    if src == dst or src not in net or dst not in net:
        raise ValueError("distinct known endpoints required")

    def visit(here, seen, route):
        if here == dst:
            yield route
            return
        for nxt, edge in net[here]:
            if nxt not in seen:
                yield from visit(nxt, seen | {nxt}, route + (edge,))
    return list(visit(src, {src}, ()))


def assess(route, conditions):
    if set(conditions.values()) - {"uncertain", "missing", "removed"}:
        raise ValueError("unsupported scenario state")
    survivors = [e for e in route if e.mode != "continuity" and
                 not any(conditions.get(g) == "removed" for g in e.groups)]
    changes = {conditions[g] for e in survivors for g in e.groups
               if g in conditions}
    return ("direct" if not survivors else "missing" if "missing" in changes
            else "uncertain" if "uncertain" in changes else "reviewable")


def audit(graph, src, dst, conditions):
    evidence = [(tuple(e.tag for e in r), assess(r, conditions))
                for r in paths(graph, src, dst)]
    # Empty graph path set is insufficient asset coverage, never a pass.
    classes = {v for _, v in evidence}
    return next((code for code in ("direct", "missing", "uncertain", "reviewable")
                 if code in classes), "missing"), evidence


def system_record(material_key, assembly_key, environment_key, approved_records):
    if None in (material_key, assembly_key, environment_key):
        return "missing"
    return ("context matched for review only"
            if (material_key, assembly_key, environment_key) in approved_records
            else "context mismatch")


def verify():
    dry, rows = audit(GRAPH, "turn_A", "housing", {})
    assert dry == "reviewable" and len(rows) == 3
    wet, rows = audit(GRAPH, "turn_A", "housing", SCENARIOS["wet"])
    assert wet == "uncertain"
    assert next(k for p, k in rows if "direct air gap" in p) == "reviewable"
    assert next(k for p, k in rows if "end surface" in p) == "uncertain"
    assert audit(GRAPH, "turn_A", "housing", {"lead wear": "removed"})[0] == "reviewable"
    assert audit(GRAPH, "turn_A", "housing", SCENARIOS["two independent end changes"])[0] == "direct"
    assert audit(GRAPH, "turn_A", "housing", SCENARIOS["unverified assembly"])[0] == "missing"
    assert audit(GRAPH, "turn_A", "housing", SCENARIOS["coupled damage"])[0] == "direct"
    assert audit(GRAPH, "turn_A", "turn_B", SCENARIOS["coupled damage"])[0] == "direct"
    severed = tuple(x for x in GRAPH if x.a != "turn_A" or x.b != "turn_B")
    isolated = severed + (Link("turn_B", "island", "other-only", "air", ()),)
    assert audit(isolated, "turn_A", "turn_B", {}) == ("missing", [])
    assert system_record("M", "A", "dry", {("M", "A", "dry")}) == "context matched for review only"
    assert system_record("M", "B", "dry", {("M", "A", "dry")}) == "context mismatch"
    assert system_record("M", "A", "wet", {("M", "A", "dry")}) == "context mismatch"
    assert system_record("M", None, "dry", {("M", "A", "dry")}) == "missing"
    try:
        audit(GRAPH+(replace(GRAPH[0], b="housing"),), "turn_A", "housing", {})
    except ValueError:
        pass
    else:
        raise AssertionError("duplicate asset accepted")


if __name__ == "__main__":
    verify()
    print("PASS: separate routes, shared-cause barrier loss, and context substitution")
    for name, updates in SCENARIOS.items():
        overall, rows = audit(GRAPH, "turn_A", "housing", updates)
        print(name, overall)
        for route, status in rows:
            print(" ", status, " -> ".join(route))
    print("EVIDENCE ONLY: reviewable is not electrical, thermal or compliance approval.")
