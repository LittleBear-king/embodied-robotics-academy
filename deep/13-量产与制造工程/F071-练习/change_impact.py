"""Toy ECN impact graph; no external records, approval, or implementation."""
from collections import deque
import sys
import unittest


GRAPH = {
    "drawing": ("bom", "workstation"),
    "bom": ("supplier", "inventory"),
    "workstation": ("fixture", "inspection"),
    "supplier": ("inventory", "receiving"),
    "inventory": ("work_order",),
    "fixture": ("inspection",),
    "inspection": ("trace_record",),
    "receiving": ("trace_record",),
    "work_order": (),
    "trace_record": (),
    "unrelated": (),
}


def audit(graph, roots, evidence):
    if not roots or set(roots) - graph.keys():
        raise ValueError("unknown or missing change root")
    if set(evidence) - graph.keys() or any(
        status not in {"reviewed", "conflict", "unknown"} for status in evidence.values()
    ):
        raise ValueError("invalid evidence")
    if any(set(targets) - graph.keys() for targets in graph.values()):
        raise ValueError("dangling dependency")
    witness = {root: (root,) for root in sorted(set(roots))}
    queue = deque(witness)
    while queue:
        point = queue.popleft()
        for target in sorted(graph[point]):
            if target not in witness:
                witness[target] = (*witness[point], target)
                queue.append(target)
    return tuple((p, witness[p], evidence.get(p, "unknown")) for p in sorted(witness))


class Test(unittest.TestCase):
    def test_independent_expected_reach(self):
        rows = dict((n, (path, status)) for n, path, status in
                    audit(GRAPH, ("drawing",), {"drawing": "reviewed", "inventory": "conflict"}))
        self.assertEqual(set(rows), {"drawing", "bom", "workstation", "supplier", "inventory",
                                     "fixture", "inspection", "receiving", "work_order", "trace_record"})
        self.assertEqual(rows["inventory"], (("drawing", "bom", "inventory"), "conflict"))
        self.assertEqual(rows["receiving"], (("drawing", "bom", "supplier", "receiving"), "unknown"))
        self.assertEqual(rows["inspection"][0], ("drawing", "workstation", "inspection"))

    def test_reversed_edges_are_not_implied(self):
        self.assertEqual(audit(GRAPH, ("inventory",), {}), (
            ("inventory", ("inventory",), "unknown"),
            ("work_order", ("inventory", "work_order"), "unknown")))

    def test_cycle_terminates_and_chooses_a_deterministic_witness(self):
        graph = {"a": ("c", "b"), "c": ("a", "d"), "b": ("d",), "d": ()}
        self.assertEqual(audit(graph, ("a",), {})[-1], ("d", ("a", "b", "d"), "unknown"))
        self.assertEqual(audit(graph, ("a",), {}), audit({k: tuple(reversed(v)) for k, v in graph.items()},
                                                         ("a",), {}))

    def test_dangling_edge_and_bad_evidence_are_not_green(self):
        for graph, root, evidence in (({"u": ("v",)}, ("u",), {}), (GRAPH, (), {}),
                                      (GRAPH, ("drawing",), {"missing": "reviewed"}),
                                      (GRAPH, ("drawing",), {"drawing": "authorized"})):
            with self.subTest(graph=graph, root=root, evidence=evidence), self.assertRaises(ValueError):
                audit(graph, root, evidence)


if __name__ == "__main__":
    if sys.argv[1:] == ["--test"]:
        unittest.main(argv=[sys.argv[0]], verbosity=2)
    elif not sys.argv[1:]:
        for point, path, state in audit(GRAPH, ("drawing",),
                                        {"drawing": "reviewed", "inventory": "conflict"}):
            print(point, state, " > ".join(path))
    else:
        raise SystemExit("usage: change_impact.py [--test]")
