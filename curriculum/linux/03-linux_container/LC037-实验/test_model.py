import unittest
from itertools import permutations, product
from model import cases,replay

class Proof(unittest.TestCase):
    def test_receipts(self):
        r=list(cases())
        self.assertEqual(len(r),9)
        for key,a,b in r:
            with self.subTest(case=key):
                self.assertEqual(a,b)
    def test_orders(self):
        prefix=[("release",k) for k in ("view-A","view-B","lease")]
        valid=0
        for order in permutations(("a","b","mid","base","scratch")):
            rows=replay(prefix+[("collect",x) for x in order])
            ok=not rows[-1][1]
            p={x:i for i,x in enumerate(order)}
            self.assertEqual(ok,max(p["a"],p["b"])<p["mid"]<p["base"])
            self.assertEqual(rows[-1][-1],0)
            valid+=ok
        self.assertEqual(valid,10)
    def test_all_root_subsets(self):
        for keep_a,keep_b,keep_l in product((False,True),repeat=3):
            prefix=[("release",k) for flag,k in zip((keep_a,keep_b,keep_l),
                    ("view-A","view-B","lease")) if not flag]
            state=replay(prefix+[("collect","scratch")])[-1]
            expected=(["a"] if keep_a else [])+(["b"] if keep_b else [])
            if keep_a or keep_b or keep_l:
                expected+=["base","mid"]
            self.assertEqual(state[2],sorted(expected))
