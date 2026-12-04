from itertools import combinations, product
from unittest import TestCase

from worlds import Observation, possible


class Worlds(TestCase):
    def test_independent_ordered_grid(self):
        sizes = range(1, 5)
        for n in sizes:
            universe = set(range(n))
            sets = [frozenset(s) for k in range(n+1) for s in combinations(universe, k)]
            histories = {("old", frozenset()), ("new", frozenset(universe))}
            histories |= {("mixed", s) for s in sets if s and s != universe}
            for labels, commit, old in product(product("ON?", repeat=n), (False, True, None),
                                                (False, True)):
                seen = Observation("Q", tuple(labels), commit, old)
                results = set()
                for _, s in histories:
                    if any(x != "?" and (i in s) != (x == "N") for i, x in enumerate(labels)):
                        continue
                    choices = (False, True) if commit is None else (commit,)
                    for sealed in choices:
                        if sealed and s != universe:
                            continue
                        results.add("new" if sealed else "old" if old else "unresolved")
                self.assertEqual(possible("Q", n, seen, True), frozenset(results))

    def test_unordered_marker_does_not_authorize_mixed(self):
        witness = Observation("Q", ("N", "O"), True, True)
        self.assertEqual(possible("Q", 2, witness, False), {"unresolved"})
        self.assertEqual(possible("Q", 2, witness, True), set())

    def test_full_payload_but_missing_commit_can_remain_ambiguous(self):
        self.assertEqual(possible("Q", 2, Observation("Q", ("N", "N"), None, True), True),
                         {"old", "new"})
        self.assertEqual(possible("Q", 2, Observation("Q", ("N", "N"), False, True), True),
                         {"old"})

    def test_scope_and_width(self):
        self.assertIsNone(possible("Q", 1, Observation("R", ("N",), True, True), True))
        with self.assertRaises(ValueError):
            possible("Q", 1, Observation("Q", ("N", "O"), True, True), True)
