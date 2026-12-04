from itertools import permutations, product
import unittest

from model import MODES, load, replay

D = load()
B, E = D["backing"], D["events"]

class ModelTests(unittest.TestCase):
    def test_baseline(self):
        last = {
            "defer": [{"a":"old-a","b":"old-b"},{"a":"v1","b":"old-b"},{"a":"v1","b":"old-b"}],
            "per_write": [{"a":"v1","b":"old-b"},{"a":"v1","b":"old-b"},{"a":"v2","b":"v3"}],
            "flush_not_forwarded": [B, B, B]
        }
        for mode, values in last.items():
            for end, stable in zip(D["cutoffs"],values):
                self.assertEqual(replay(B,E,end,mode)["after_paper_loss"],stable)
        for mode in MODES:
            r = replay(B,E,6,mode)
            self.assertEqual(r["live"], {"a":"v2","b":"v3"})
            self.assertEqual([line[2] for line in r["ledger"] if line[1]=="observed"],["v1","v2"])
        self.assertEqual(replay(B,E,3,"flush_not_forwarded")["ledger"][-1][1],"flush-ack-only")

    def test_boundaries(self):
        d = replay(B,E,2,"defer")
        self.assertEqual(d["after_paper_loss"], B)
        self.assertEqual(d["live"], {"a":"v1","b":"old-b"})
        for events, end, mode in [
            (E,False,"defer"), (E,2,"other"), (E+[[2,"flush","",""]],3,"defer"),
            ([[0,"write","x","v"]],1,"defer"), ([[False,"flush","",""]],1,"defer"),
            ([[0,"read","a","bad"]],1,"defer")
        ]:
            with self.assertRaises(ValueError):
                replay(B,events,end,mode)

    def test_grid(self):
        base = {"a":"origin","b":"origin"}
        for ops in product(("omit","a","b","flush"), repeat=5):
            rows = [[t,"flush","",""] if op=="flush" else [t,"write",op,str(t)]
                    for t,op in enumerate(ops) if op!="omit"]
            for mode, end in product(MODES,range(6)):
                eligible = [t for t in range(end) if ops[t]=="flush"]
                horizon = (end-1 if mode=="per_write" else
                           max(eligible,default=-1) if mode=="defer" else -1)
                r = replay(base,rows,end,mode)
                for field, limit in (("live",end-1),("after_paper_loss",horizon)):
                    expected = {}
                    for symbol in base:
                        indices = [t for t in range(limit+1) if ops[t]==symbol]
                        expected[symbol] = str(max(indices)) if indices else "origin"
                    self.assertEqual(r[field],expected)

    def test_permutations(self):
        for order in permutations(E):
            self.assertEqual(replay(B,order,6,"defer"),replay(B,E,6,"defer"))

if __name__ == "__main__":
    unittest.main()
