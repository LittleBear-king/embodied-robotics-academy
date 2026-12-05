import itertools
import unittest
from paper_service import EDGES, KINDS, SEEDS, affected, lookup, plan

class Verify(unittest.TestCase):
    def test_named_cases(self):
        self.assertEqual(lookup("cover", "c1", "c2", "r1", None),
                         ("plan-only", (("S",), (), ("E","G","I","P","Q","T","U"))))
        self.assertEqual(lookup("tool", "a1", "a2", "r1", "k2")[1],
                         (("G","Q","T"), (), ("E","I","P","S","U")))
        self.assertEqual(lookup("vision", "v1", "v2", "r1", "kv")[1],
                         (("I","P","Q"), ("E",), ("G","S","T","U")))
    def test_rejections(self):
        for query, verdict in (
            (("tool","a2","a1","r1","k2"), "no-rule"),
            (("tool","a1","a3","r1","k3"), "no-rule"),
            (("tool","a1","a2","r2","k2"), "wrong-context"),
            (("tool","a1","a2","r1",None), "wrong-context"),
            (("vision","v1","v2","r1","k2"), "wrong-context"),
        ):
            self.assertEqual(lookup(*query), (verdict, None))
        with self.assertRaises(ValueError):
            plan("cc","c")
        with self.assertRaises(ValueError):
            plan("","x")
        with self.assertRaises(ValueError):
            plan("g","",(("g","x"),))
    def test_seed_worlds(self):
        by_asset = {"S": "g", "T": "f", "G": "f", "I": "c", "E": "m",
                    "U": "t", "P": "cmt", "Q": "fcmt"}
        keys = sorted(SEEDS)
        for values in itertools.product((0, 1, 2), repeat=len(keys)):
            status = dict(zip(keys, values))
            must = {k for k, v in status.items() if v == 2}
            may = {k for k, v in status.items() if v == 1}
            world_hits = []
            for pick in itertools.product((False,True), repeat=len(may)):
                world = must | {key for key, use in zip(sorted(may), pick) if use}
                world_hits.append({k for (k,s) in by_asset.items() if world & set(s)})
            everyone = set.intersection(*world_hits)
            anyone = set.union(*world_hits)
            expect = tuple(tuple(sorted(s)) for s in (everyone,anyone-everyone,KINDS.keys()-anyone))
            self.assertEqual(plan(must, may), expect)
            self.assertEqual(plan(must, may, EDGES[::-1] + EDGES[:2]), expect)
    def test_cycle_grid(self):
        names = "abc"
        universe = tuple((a,b) for a in names for b in names if a != b)
        for selects in itertools.product((False, True), repeat=6):
            edges = tuple(x for x,b in zip(universe, selects) if b)
            for source in names:
                expect = {source}
                for length in (2, 3):
                    for path in itertools.permutations(names, length):
                        if path[0] == source and all(e in edges for e in zip(path,path[1:])):
                            expect.add(path[-1])
                self.assertEqual(affected(source, edges), expect)
