import unittest
from itertools import product

from model import analyze, fixture


class TestImpact(unittest.TestCase):
    def test_examples(self):
        f = fixture()
        nodes, seed, edges = (f[k] for k in ("nodes", "seed", "edges"))
        self.assertEqual(analyze(nodes, seed, edges), f["expected"])
        self.assertEqual(analyze(nodes[::-1], seed, edges[::-1]), f["expected"])
        for state in ("open", "closed"):
            result = analyze(nodes, seed, [[a,b,state if k == "unknown" else k] for a,b,k in edges])
            self.assertEqual(result["lower"], result["upper"])
            self.assertEqual(result["lower"], f["expected"]["upper" if state == "open" else "lower"])
        self.assertEqual(analyze(nodes, seed, [])["upper"], [seed])
        with self.assertRaises(ValueError):
            analyze(nodes, seed, edges + edges[:1])
        with self.assertRaises(ValueError):
            analyze(nodes, seed, [["change","unlisted","open"]])
        with self.assertRaises(ValueError):
            analyze(nodes, seed, [["change","worker","unspecified"]])

    def test_product_against_path_reference(self):
        nodes = ["a", "b", "c"]
        pairs = [(a,b) for a in nodes for b in nodes if a != b]
        for vector in product(("open", "closed", "unknown"), repeat=len(pairs)):
            lookup = dict(zip(pairs, vector))
            edges = [[a,b,k] for (a,b),k in lookup.items()]
            r = analyze(nodes, "a", edges)
            for col, allowed in (("lower", {"open"}), ("upper", {"open", "unknown"})):
                want = ["a"]
                for dest, mid in (("b", "c"), ("c", "b")):
                    if lookup["a",dest] in allowed or (lookup["a",mid] in allowed and lookup[mid,dest] in allowed):
                        want.append(dest)
                self.assertEqual(r[col], want)
            self.assertTrue(set(r["lower"]) <= set(r["upper"]))
