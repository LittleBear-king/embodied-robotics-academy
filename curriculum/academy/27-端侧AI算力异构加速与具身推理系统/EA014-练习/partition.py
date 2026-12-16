"""Synthetic graph placement validation, no execution providers or models."""
from dataclasses import dataclass
from graphlib import CycleError, TopologicalSorter


@dataclass(frozen=True)
class Node:
    key: str
    parents: tuple
    candidates: tuple


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def graph_order(nodes):
    by_id = {n.key: n for n in nodes}
    need(len(by_id) == len(nodes), "duplicate node")
    for node in nodes:
        need(node.candidates and len(set(node.candidates)) == len(node.candidates), "provider list")
        need(len(set(node.parents)) == len(node.parents), "duplicate edge")
        need(set(node.parents) <= by_id.keys(), "unknown parent")
    try:
        order = list(TopologicalSorter({n.key: n.parents for n in nodes}).static_order())
    except CycleError as exc:
        raise ValueError("cycle") from exc
    return by_id, order


def make_plan(nodes, priority):
    by_id, order = graph_order(nodes)
    need(len(set(priority)) == len(priority), "duplicate priority")
    result = {}
    for key in order:
        allowed = by_id[key].candidates
        selected = next((p for p in priority if p in allowed), None)
        need(selected is not None, "no selected provider")
        result[key] = selected
    return result


def audit(nodes, plan):
    by_id, _ = graph_order(nodes)
    need(plan.keys() == by_id.keys(), "incomplete plan")
    need(all(plan[n.key] in n.candidates for n in nodes), "unsupported owner")
    edges = {(p, n.key) for n in nodes for p in n.parents}
    crossing = tuple(sorted((a, b) for a, b in edges if plan[a] != plan[b]))
    same = {key: set() for key in by_id}
    for a, b in edges - set(crossing):
        same[a].add(b)
        same[b].add(a)
    groups = []
    todo = set(same)
    while todo:
        stack = [min(todo)]
        group = set()
        while stack:
            v = stack.pop()
            if v not in group:
                group.add(v)
                todo.remove(v)
                stack.extend(same[v] - group)
        groups.append(tuple(sorted(group)))
    return crossing, tuple(sorted(groups))


def main():
    nodes = [
        Node("root", (), ("P", "Q")),
        Node("left", ("root",), ("Q",)),
        Node("right", ("root",), ("P",)),
        Node("merge", ("left", "right"), ("P", "Q")),
        Node("last", ("merge",), ("P",)),
    ]
    pq = make_plan(nodes, ("P", "Q"))
    qp = make_plan(nodes[::-1], ("Q", "P"))
    need(pq == {"root": "P", "left": "Q", "right": "P", "merge": "P", "last": "P"}, "P-first")
    need(qp == {"root": "Q", "left": "Q", "right": "P", "merge": "Q", "last": "P"}, "Q-first")
    need(audit(nodes, pq) == ((("left", "merge"), ("root", "left")),
                              (("last", "merge", "right", "root"), ("left",))), "P cuts")
    need(audit(nodes, qp) == ((("merge", "last"), ("right", "merge"), ("root", "right")),
                              (("last",), ("left", "merge", "root"), ("right",))), "Q cuts")
    for test, reason in [
        (lambda: make_plan(nodes, ("P",)), "no selected provider"),
        (lambda: audit(nodes, dict(pq, left="P")), "unsupported owner"),
        (lambda: audit(nodes, {k: v for k, v in pq.items() if k != "merge"}), "incomplete plan"),
    ]:
        try:
            test()
        except ValueError as err:
            need(str(err) == reason, "wrong rejection")
        else:
            raise RuntimeError("invalid assignment passed")
    print("P-first: two abstract cut edges, two same-provider components")
    print("Q-first: three abstract cut edges, three same-provider components")
    print("no-provider, unsupported-owner, and missing-node controls rejected")
    print("static synthetic assignment only; no actual provider, model, execution or device")


if __name__ == "__main__":
    main()
