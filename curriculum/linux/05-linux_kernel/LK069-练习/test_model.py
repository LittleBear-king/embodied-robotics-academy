import json
import unittest
from copy import deepcopy
from itertools import permutations, product
from pathlib import Path

from model import assess, audit


CASES = json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))


def pair_path(i, a, b):
    return dict(id=str(i), steps=[["+", a], ["+", b], ["-", b], ["-", a]])


class Cases(unittest.TestCase):
    def test_fixed(self):
        expected = [["A", "B", "A"], ["A", "B", "C", "A"], None, None, None, None]
        for row, witness in zip(CASES, expected, strict=True):
            self.assertEqual(assess(row)["witness"], witness)

    def test_all_64_graphs_via_global_ranking(self):
        candidates = list(permutations("ABC", 2))
        orders = list(permutations("ABC"))
        for bits in product((0, 1), repeat=6):
            expected_edges = [e for flag, e in zip(bits, candidates) if flag]
            paths = [pair_path(i, a, b) for i, (a, b) in enumerate(expected_edges)]
            if not paths:
                paths = [dict(id="empty", steps=[])]
            out = assess(dict(id="grid", paths=paths))
            self.assertEqual({tuple(e[:2]) for e in out["evidence"]}, set(expected_edges))
            compatible = [n for n in orders if all(n.index(a) < n.index(b)
                                                  for a, b in expected_edges)]
            self.assertEqual(out["status"], "no_cycle_in_input" if compatible else "cycle_candidate")
            if not compatible:
                w = out["witness"]
                self.assertEqual(w[0], w[-1])
                self.assertTrue(all(pair in expected_edges for pair in zip(w, w[1:])))

    def test_edge_provenance_and_released_locks(self):
        raw = assess(CASES[3])
        self.assertIn(["A", "C", [["one", 3], ["two", 2]]], raw["evidence"])
        out = assess(CASES[4])
        self.assertEqual({tuple(e[:2]) for e in out["evidence"]}, {("A", "B"), ("B", "C")})
        self.assertEqual(out["status"], "no_cycle_in_input")

    def test_path_order_is_not_dependency(self):
        out = assess(CASES[2])
        self.assertEqual(out["evidence"], [["B", "A", [["two", 2]]]])
        self.assertIsNone(out["witness"])

    def test_malformed_or_unfinished(self):
        for steps in ([["+", "A"], ["+", "A"]], [["-", "A"]], [["+", "A"]],
                      [["try", "A"]], [["+", ""]], [["+", "A", "X"]]):
            with self.subTest(steps=steps), self.assertRaises(ValueError):
                assess(dict(id="invalid", paths=[dict(id="one", steps=steps)]))

    def test_duplicate_and_no_mutation(self):
        rows = deepcopy(CASES)
        with self.assertRaises(ValueError):
            audit(rows + [rows[0]])
        self.assertEqual(audit(rows), audit(reversed(rows)))
        self.assertEqual(rows, CASES)


if __name__ == "__main__":
    unittest.main()
