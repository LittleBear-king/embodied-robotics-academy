from itertools import combinations, product
import unittest

from model import rollback


class Rollback(unittest.TestCase):
    def test_empty_vs_commit(self):
        self.assertEqual(rollback("A", {})["acquired"], "")
        self.assertEqual(rollback("A", {})["status"], "clean")
        self.assertEqual(rollback(None, {})["transferred"], "ABCDE")

    def test_other_branch(self):
        r = rollback("final", dict(zip("ABCDE", ("ok", "ok", "held", "ok", "ok"))))
        self.assertEqual((r["released"], r["held"], r["remaining"], r["blocked"]),
                         ("EDB", "C", "AC", {"A": "C"}))
        self.assertEqual((r["first"], r["prior"]), ("final", "old-untouched"))

    def test_unknown_is_not_known_held(self):
        r = rollback("final", dict(zip("ABCDE", ("ok", "ok", "ok", "unknown", "ok"))))
        self.assertEqual((r["released"], r["held"], r["unknown"], r["remaining"]),
                         ("E", "", "D", "ABCD"))
        self.assertEqual(r["blocked"], {"A": "BC", "B": "D", "C": "D"})

    def test_successful_unwind_does_not_erase_first_failure(self):
        self.assertEqual(rollback("C", {"A": "ok", "B": "ok"})["first"], "C")
        self.assertEqual(rollback("C", {"A": "ok", "B": "ok"})["released"], "BA")

    def test_bad_inputs(self):
        for failure, outcomes in [("B", {}), ("B", {"A": "nope"}),
                                  ("B", {"A": "ok", "B": "ok"}), ("AB", {}),
                                  (None, {"A": "ok"}), ("B", [])]:
            with self.subTest((failure, outcomes)), self.assertRaises(ValueError):
                rollback(failure, outcomes)

    def test_independent_subset_search(self):
        rules = ("AB", "AC", "BD", "CD", "DE")
        worlds = inspected = 0
        for n, fail in enumerate(("A", "B", "C", "D", "E", "final")):
            src = "ABCDE"[:n]
            for vector in product(("ok", "held", "unknown"), repeat=n):
                world = dict(zip(src, vector))
                feasible_union = set()
                for size in range(n + 1):
                    for group in combinations(src, size):
                        inspected += 1
                        if (all(world[node] == "ok" for node in group)
                                and all(a not in group or b not in src or b in group
                                        for a, b in rules)):
                            feasible_union.update(group)
                r = rollback(fail, world)
                self.assertEqual(set(r["released"]), feasible_union)
                self.assertEqual(set(r["remaining"]), set(src) - feasible_union)
                self.assertEqual(len(r["released"]), len(feasible_union))
                self.assertEqual(r["first"], fail)
                worlds += 1
        self.assertEqual((worlds, inspected), (364, 9331))


if __name__ == "__main__":
    unittest.main()
