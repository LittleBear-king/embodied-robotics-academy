"""Authored dependency graph only; no model parsing or execution."""
from dataclasses import dataclass
from graphlib import CycleError, TopologicalSorter


@dataclass(frozen=True)
class Node:
    label: str
    cost: int
    parents: tuple


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def audit(rows, output):
    names = {}
    for node in rows:
        need(node.label not in names, "duplicate label")
        need(type(node.cost) is int and node.cost >= 0, "invalid cost")
        need(len(node.parents) == len(set(node.parents)), "duplicate dependency")
        names[node.label] = node
    need(output in names, "missing output")
    for node in rows:
        need(set(node.parents) <= names.keys(), "unknown dependency")
    try:
        order = tuple(TopologicalSorter({key: row.parents for key, row in names.items()}).static_order())
    except CycleError as exc:
        raise ValueError("cycle") from exc
    relevant = set()
    pending = [output]
    while pending:
        key = pending.pop()
        if key not in relevant:
            relevant.add(key)
            pending.extend(names[key].parents)
    finish = {}
    for key in order:
        if key in relevant:
            row = names[key]
            finish[key] = row.cost + max((finish[p] for p in row.parents), default=0)
    return sum(names[k].cost for k in relevant), finish[output], tuple(sorted(names.keys() - relevant)), dict(sorted(finish.items()))


def main():
    base = [
        Node("out", 1, ("b", "c")),
        Node("a", 2, ()),
        Node("b", 4, ("a",)),
        Node("c", 6, ("a",)),
        Node("unrelated", 50, ()),
    ]
    expected = (13, 9, ("unrelated",), {"a": 2, "b": 6, "c": 8, "out": 9})
    need(audit(base, "out") == expected, "hand witness")
    need(audit(base[::-1], "out") == expected, "record order")
    shorter_b = [Node("b", 1, ("a",)) if row.label == "b" else row for row in base]
    shorter_c = [Node("c", 1, ("a",)) if row.label == "c" else row for row in base]
    need(audit(shorter_b, "out")[:2] == (10, 9), "noncritical branch witness")
    need(audit(shorter_c, "out")[:2] == (8, 7), "critical branch change witness")
    for trial, reason in [
        (base + [Node("copy", 2, ("missing",))], "unknown dependency"),
        (base + [Node("a", 1, ())], "duplicate label"),
        (base + [Node("cyc", 1, ("cyc",))], "cycle"),
    ]:
        try:
            audit(trial, "out")
        except ValueError as error:
            need(str(error) == reason, "wrong rejection")
        else:
            raise RuntimeError("bad graph was accepted")
    print("relevant serial work=13 and longest path=9; unrelated cost 50 excluded")
    print("shorten b to 1: work=10 longest=9; shorten c to 1: work=8 longest=7")
    print("row order invariant; unknown dependency, duplicate label and cycle rejected")
    print("paper DAG only; no model, hardware, network or execution timing")


if __name__ == "__main__":
    main()
