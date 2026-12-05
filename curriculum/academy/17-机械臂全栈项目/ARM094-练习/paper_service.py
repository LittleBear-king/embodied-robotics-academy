"""Small, self-contained configuration-change example. No devices or file reads."""
from dataclasses import dataclass

KINDS = {"T": "measure", "G": "measure", "I": "measure",
         "E": "measure", "U": "measure", "P": "recompute",
         "Q": "verify", "S": "verify"}
SEEDS = frozenset("gfcmt")
EDGES = (("g", "S"), ("f", "T"), ("f", "G"), ("c", "I"),
         ("m", "E"), ("I", "P"), ("E", "P"), ("U", "P"),
         ("T", "Q"), ("G", "Q"), ("P", "Q"), ("t", "U"))

def affected(seeds, edges):
    adjacent = {}
    for s, t in edges:
        adjacent.setdefault(s, set()).add(t)
    seen = set(seeds)
    todo = list(seen)
    while todo:
        here = todo.pop()
        for there in adjacent.get(here, ()):
            if there not in seen:
                seen.add(there)
                todo.append(there)
    return seen

def plan(certain, possible, edges=EDGES):
    certain, possible = set(certain), set(possible)
    edges = tuple(edges)
    if (certain & possible) or not (certain | possible) <= SEEDS:
        raise ValueError("invalid source declarations")
    if any(a not in (SEEDS | KINDS.keys()) or b not in KINDS for a, b in edges):
        raise ValueError("bad edge endpoint")
    must = affected(certain, edges) & KINDS.keys()
    may = (affected(certain | possible, edges) & KINDS.keys()) - must
    return tuple(tuple(sorted(s)) for s in (must, may, KINDS.keys() - must - may))

@dataclass(frozen=True)
class Rule:
    slot: str
    original: str
    substitute: str
    revision: str
    kit: str | None
    certain: str
    possible: str

RULES = (
    Rule("cover", "c1", "c2", "r1", None, "g", ""),
    Rule("tool", "a1", "a2", "r1", "k2", "f", ""),
    Rule("tool", "a2", "a3", "r2", "k3", "f", ""),
    Rule("vision", "v1", "v2", "r1", "kv", "c", "m"),
)

def lookup(slot, original, substitute, revision, kit):
    hits = [r for r in RULES
            if (r.slot, r.original, r.substitute) == (slot, original, substitute)]
    if not hits:
        return "no-rule", None
    admissible = [r for r in hits if r.revision == revision and r.kit == kit]
    if not admissible:
        return "wrong-context", None
    if len(admissible) != 1:
        return "conflicting-rules", None
    r = admissible[0]
    return "plan-only", plan(r.certain, r.possible)

if __name__ == "__main__":
    for query in (("cover", "c1", "c2", "r1", None),
                  ("tool", "a1", "a2", "r1", "k2"),
                  ("vision", "v1", "v2", "r1", "kv"),
                  ("tool", "a1", "a3", "r1", "k3")):
        print(query, lookup(*query))
