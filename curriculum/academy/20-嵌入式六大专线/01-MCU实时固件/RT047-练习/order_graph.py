from itertools import product
import json
import sys
import unittest


def validate(nodes, edges):
    if len(nodes) != len(set(nodes)) or any(a not in nodes or b not in nodes for a, b in edges):
        raise ValueError("unregistered vertex")


def edge_cycle(nodes, edges):
    validate(nodes, edges)
    adjacency = {v: sorted({b for a, b in edges if a == v}) for v in nodes}
    passing, done = [], set()

    def descend(v):
        if v in passing:
            return passing[passing.index(v):] + [v]
        if v in done:
            return None
        passing.append(v)
        for dst in adjacency[v]:
            cycle = descend(dst)
            if cycle:
                return cycle
        passing.pop()
        done.add(v)
        return None

    for start in sorted(nodes):
        found = descend(start)
        if found is not None:
            return found
    return None


def closure(nodes, edges):
    validate(nodes, edges)
    reachable = set(edges)
    for pivot in nodes:
        for source in nodes:
            for dest in nodes:
                if (source, pivot) in reachable and (pivot, dest) in reachable:
                    reachable.add((source, dest))
    return tuple(v for v in sorted(nodes) if (v, v) in reachable)


def observed_edges(tasks, owners, waits):
    if len(tasks) != len(set(tasks)):
        raise ValueError("duplicate task")
    if any(task not in tasks for task in tuple(owners.values()) + tuple(waits)):
        raise ValueError("unknown task")
    if any(lock not in owners for lock in waits.values()):
        return None
    return [(waiter, owners[lock]) for waiter, lock in waits.items()]


def report():
    tasks = ("x", "y", "z")
    locks = ("A", "B", "C")
    actual = observed_edges(tasks, {"A": "x", "B": "y", "C": "z"},
                                  {"x": "B", "y": "C", "z": "A"})
    unknown = observed_edges(tasks, {"A": "x"}, {"y": "B"})
    before = [("A", "B"), ("B", "C"), ("C", "A")]
    reviewed = [("A", "B"), ("B", "C"), ("A", "C")]
    return dict(order_cycle=edge_cycle(locks, before),
                reviewed_cycle=edge_cycle(locks, reviewed),
                simultaneous_wait=edge_cycle(tasks, actual),
                incomplete_snapshot=("unknown" if unknown is None else "complete"))


class Tests(unittest.TestCase):
    def test_witness(self):
        self.assertEqual(report(), dict(order_cycle=["A", "B", "C", "A"],
                         reviewed_cycle=None, simultaneous_wait=["x", "y", "z", "x"],
                         incomplete_snapshot="unknown"))
        self.assertEqual(edge_cycle(("A",), [("A", "A")]), ["A", "A"])

    def test_grid(self):
        nodes = ("A", "B", "C", "D")
        possible = [(a, b) for a in nodes for b in nodes if a != b]
        n = 0
        for flags in product((False, True), repeat=len(possible)):
            edges = [e for yes, e in zip(flags, possible) if yes]
            witness = edge_cycle(nodes, edges)
            self.assertEqual(bool(witness), bool(closure(nodes, edges)))
            if witness:
                self.assertEqual(witness[0], witness[-1])
                self.assertTrue(all(e in edges for e in zip(witness, witness[1:])))
            n += 1
        self.assertEqual(n, 4096)

    def test_invalid(self):
        for fn in (edge_cycle, closure):
            with self.assertRaises(ValueError):
                fn(("A",), [("A", "X")])
        self.assertIsNone(observed_edges(("a",), {}, {"a": "missing"}))
        with self.assertRaises(ValueError):
            observed_edges(("a",), {"L": "b"}, {})


if __name__ == "__main__":
    if sys.argv[1:] == ["report"]:
        print(json.dumps(report(), sort_keys=True))
    else:
        unittest.main()
