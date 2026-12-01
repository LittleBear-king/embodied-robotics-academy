"""Toy paperwork fault tree. No real operations or external observations."""
from itertools import combinations
import unittest

LEAVES = ("stale", "review_missing", "key_mix", "comparison_missing")


def paths(active):
    active = set(active)
    if not active <= set(LEAVES):
        raise ValueError("unknown fictional leaf")
    found = set()
    if {"stale", "review_missing"} <= active:
        found.add("stale-preview")
    if {"key_mix", "comparison_missing"} <= active:
        found.add("wrong-context")
    return frozenset(found)


def cut_sets():
    found = []
    for size in range(len(LEAVES)+1):
        for subset in combinations(LEAVES, size):
            subset = frozenset(subset)
            if paths(subset) and not any(x <= subset for x in found):
                found.append(subset)
    return set(found)


def monitor_holes(points):
    points = set(points)
    if not points <= set(LEAVES):
        raise ValueError("unknown monitor point")
    return {cut for cut in cut_sets() if cut.isdisjoint(points)}


class Tests(unittest.TestCase):
    def test_no_single_failure(self):
        for leaf in LEAVES:
            self.assertEqual(paths([leaf]), frozenset())

    def test_alternative_paths(self):
        self.assertEqual(paths(LEAVES[:2]), {"stale-preview"})
        self.assertEqual(paths(LEAVES[2:]), {"wrong-context"})
        self.assertEqual(paths(LEAVES), {"stale-preview", "wrong-context"})

    def test_exact_cut_sets(self):
        self.assertEqual(cut_sets(), {frozenset(LEAVES[:2]), frozenset(LEAVES[2:])})

    def test_monitor_not_same_path_twice(self):
        self.assertEqual(monitor_holes({"stale", "review_missing"}), {frozenset(LEAVES[2:])})
        self.assertEqual(monitor_holes({"stale", "key_mix"}), set())
        self.assertEqual(paths(LEAVES), {"stale-preview", "wrong-context"})

    def test_invalid(self):
        with self.assertRaises(ValueError):
            paths(["unknown"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
