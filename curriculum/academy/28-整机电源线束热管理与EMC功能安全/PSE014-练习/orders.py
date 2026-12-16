"""Offline schedules of fictional museum paperwork."""
from itertools import permutations
import json

NODES = ("A", "B", "C", "D")


def exhaustive(nodes, edges):
    outcomes = set()
    for order in permutations(nodes):
        pos = {value: i for i, value in enumerate(order)}
        if all(pos[a] < pos[b] for a, b in edges):
            outcomes.add(order)
    return outcomes


def ideal_walk(nodes, edges):
    predecessors = {v: set() for v in nodes}
    for a, b in edges:
        predecessors[b].add(a)
    outcomes = set()
    def visit(prefix, done):
        if len(done) == len(nodes):
            outcomes.add(prefix)
            return
        for item in nodes:
            if item not in done and predecessors[item] <= done:
                visit(prefix + (item,), done | {item})
    visit((), set())
    return outcomes


def main():
    fork = (("A", "B"), ("A", "C"), ("B", "D"), ("C", "D"))
    cases = (
        ("diamond", NODES, fork, 2),
        ("fixed_tie", NODES, fork + (("B", "C"),), 1),
        ("transitive", NODES, fork + (("A", "D"),), 2),
        ("duplicate", NODES, fork + fork, 2),
        ("cyclic", NODES, fork + (("D", "A"),), 0),
        ("self", NODES, (("B", "B"),), 0),
        ("isolated", NODES, (("A", "B"),), 12),
        ("empty", (), (), 1),
    )
    answers = {}
    for tag, nodes, edges, count in cases:
        x = exhaustive(nodes, edges)
        y = ideal_walk(nodes, edges)
        if x != y or len(x) != count:
            raise RuntimeError(tag)
        answers[tag] = ["".join(o) for o in sorted(x)]
    edges = tuple((a, b) for a in NODES[:3] for b in NODES[:3] if a != b)
    for mask in range(1 << len(edges)):
        subset = tuple(e for i, e in enumerate(edges) if mask & (1 << i))
        if ideal_walk(NODES[:3], subset) != exhaustive(NODES[:3], subset):
            raise RuntimeError("subset crosscheck")
    print(json.dumps({"cases": answers, "graph_subsets": 64}, sort_keys=True))


if __name__ == "__main__":
    main()
