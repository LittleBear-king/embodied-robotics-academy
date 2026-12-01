"""Offline synthetic requirement trace and unique effort costing, never system changes."""
from collections import deque
from dataclasses import dataclass
import unittest


@dataclass(frozen=True)
class Effort:
    points: int | None
    impact: int
    likelihood: int


def trace(root, edges, effort):
    pending = deque([root])
    seen = set()
    while pending:
        x = pending.popleft()
        if x in seen:
            continue
        seen.add(x)
        pending.extend(edges.get(x, ()))
    work = seen-{root}
    missing = tuple(sorted(x for x in work if x not in effort or effort[x].points is None))
    ready = [x for x in sorted(work) if x in effort]
    if any(effort[x].impact not in (1, 2, 3) or effort[x].likelihood not in (1, 2, 3)
           or (effort[x].points is not None and effort[x].points < 0) for x in ready):
        raise ValueError("invalid classroom scale")
    cost = sum(effort[x].points for x in ready if effort[x].points is not None)
    ranks = tuple(sorted(((x, effort[x].impact*effort[x].likelihood) for x in ready),
                         key=lambda item: (-item[1], item[0])))
    return tuple(sorted(work)), cost, missing, ranks


EDGES = {"noise-limit": ["interface", "docs"], "interface": ["filter", "test"],
         "filter": ["test"], "docs": ["test"], "test": ["interface"]}
EFFORT = {"interface": Effort(2, 3, 2), "filter": Effort(3, 3, 3),
          "docs": Effort(1, 1, 1), "test": Effort(2, 3, 1), "unused": Effort(100, 3, 3)}


class Tests(unittest.TestCase):
    def test_diamond_cycle_once_and_ranking(self):
        self.assertEqual(trace("noise-limit", EDGES, EFFORT),
                         (("docs", "filter", "interface", "test"), 8, (),
                          (("filter", 9), ("interface", 6), ("test", 3), ("docs", 1))))

    def test_unpriced_is_not_zero_cost(self):
        uncertain = {**EFFORT, "filter": Effort(None, 3, 3)}
        self.assertEqual(trace("noise-limit", EDGES, uncertain)[1:3], (5, ("filter",)))

    def test_missing_estimate_and_unrelated(self):
        estimate = {k: v for k, v in EFFORT.items() if k != "docs"}
        self.assertEqual(trace("noise-limit", EDGES, estimate)[1:3], (7, ("docs",)))

    def test_wrong_root_cannot_inherit_cost(self):
        self.assertEqual(trace("another", EDGES, EFFORT), ((), 0, (), ()))

    def test_bad_scale_is_invalid_not_cheap(self):
        for bad in (Effort(-1, 3, 3), Effort(2, 4, 1)):
            with self.assertRaises(ValueError):
                trace("noise-limit", EDGES, {**EFFORT, "filter": bad})


if __name__ == "__main__":
    unittest.main(verbosity=2)
