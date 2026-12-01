"""Graph of imaginary channels only. Not a HIL setup or permission decision."""
from collections import defaultdict
from dataclasses import dataclass, replace
import sys
import unittest


@dataclass(frozen=True)
class Edge:
    tail: str
    head: str
    status: str = "open"
    authority: str = ""
    independent_receipt: bool = False
    current: bool = True


SOURCE, SINK = "synthetic-origin", "out-of-scope"
BASE = (
    Edge(SOURCE, "controller-model"),
    Edge("controller-model", "paper-recorder"),
    Edge("controller-model", "candidate-boundary", "blocked", "paper-B", True),
    Edge("candidate-boundary", SINK),
)


def audit(edges, *, surveyed):
    if type(surveyed) is not bool:
        raise ValueError("explicit survey scope needed")
    next_edges = defaultdict(list)
    pairs = set()
    for e in edges:
        key = (e.tail, e.head)
        if key in pairs or e.status not in ("open", "blocked", "unknown"):
            raise ValueError("ambiguous edge")
        pairs.add(key)
        next_edges[e.tail].append(e)

    def traverse(node, stack):
        if node == SINK:
            yield stack
        else:
            visited = {SOURCE} | {e.head for e in stack}
            for edge in next_edges[node]:
                if edge.head not in visited:
                    yield from traverse(edge.head, stack+(edge,))

    def effective(e):
        return (e.status == "blocked" and e.independent_receipt and e.current
                and e.authority not in ("", "controller-model"))

    routes = tuple(traverse(SOURCE, ()))
    blocked, unknown, open_routes = [], [], []
    for path in routes:
        nodes = tuple(e.head for e in path)
        if any(effective(e) for e in path):
            blocked.append(nodes)
        elif any(e.status != "open" for e in path):
            unknown.append(nodes)
        else:
            open_routes.append(nodes)
    outcome = ("paper-conflict" if open_routes else
               "paper-missing" if not surveyed or unknown or not routes else
               "paper-contained-in-declared-graph")
    return outcome, blocked, unknown, open_routes


class Checks(unittest.TestCase):
    def test_base_only_paper(self):
        state, blocked, unknown, open_routes = audit(BASE, surveyed=True)
        self.assertEqual(state, "paper-contained-in-declared-graph")
        self.assertEqual(blocked, [("controller-model", "candidate-boundary", SINK)])
        self.assertFalse(unknown or open_routes)

    def test_no_traffic_is_not_a_barrier(self):
        self.assertEqual(audit(BASE[:2] + (replace(BASE[2], independent_receipt=False), BASE[3]),
                               surveyed=True)[0], "paper-missing")

    def test_current_and_authority(self):
        for change in (replace(BASE[2], current=False),
                       replace(BASE[2], authority="controller-model"),
                       replace(BASE[2], authority="")):
            self.assertEqual(audit(BASE[:2]+(change, BASE[3]), surveyed=True)[0],
                             "paper-missing")

    def test_declared_side_route_or_incomplete_graph(self):
        self.assertEqual(audit(BASE+(Edge("paper-recorder", SINK),), surveyed=True)[0],
                         "paper-conflict")
        self.assertEqual(audit(BASE, surveyed=False)[0], "paper-missing")
        self.assertEqual(audit(BASE[:2], surveyed=True)[0], "paper-missing")

    def test_blocked_upstream_of_unknown_downstream(self):
        self.assertEqual(audit(BASE[:3]+(replace(BASE[3], status="unknown"),),
                               surveyed=True)[0], "paper-contained-in-declared-graph")

    def test_loop_or_ambiguous_record(self):
        self.assertEqual(audit(BASE+(Edge("paper-recorder", "controller-model"),),
                               surveyed=True)[0], "paper-contained-in-declared-graph")
        for bad in (BASE+(BASE[0],), BASE+(Edge("x", "y", "probably"),)):
            with self.assertRaises(ValueError):
                audit(bad, surveyed=True)


def demo():
    print("PAPER GRAPH ONLY; no actual hardware or approval")
    for name, graph, surveyed in (
        ("declared", BASE, True),
        ("self-report", BASE[:2]+(replace(BASE[2], authority="controller-model"), BASE[3]), True),
        ("alternative-route", BASE+(Edge("paper-recorder", SINK),), True),
        ("survey-not-confirmed", BASE, False)):
        print(name, audit(graph, surveyed=surveyed))


if __name__ == "__main__":
    if sys.argv[1:] == ["--test"]:
        unittest.main(argv=[sys.argv[0]], verbosity=2)
    elif not sys.argv[1:]:
        demo()
    else:
        raise SystemExit("pass no arguments or --test")
