from itertools import permutations
import unittest
from model import load,replay

class Cases(unittest.TestCase):
    def test_fixed(self):
        for f in load():
            with self.subTest(case=f["name"]):
                r=replay(f)
                self.assertEqual([list(r[k].values()) for k in ("actual","attempts","difference")],f["expect"])

    def test_orders(self):
        entries=(("dispatch",),("dispatch",),("cancel",),("result","a",1,"ok"),("result","b",1,"ok"))
        for order in set(permutations(entries)):
            n=sum(x[0]=="dispatch" for x in order[:order.index(("cancel",))])
            r=replay(dict(events=order))
            for j,k in enumerate(("a","b","c")):
                if j>=n:
                    expected="skipped"
                else:
                    d=[i for i,x in enumerate(order) if x[0]=="dispatch"][j]
                    expected="matched" if order.index(("result",k,1,"ok"))>d else "inflight"
                self.assertEqual(r["actual"][k],expected)
                self.assertEqual(r["attempts"][k],int(j<n))

    def test_stale(self):
        r=replay(load()[3])
        self.assertEqual(r["trace"][3][1:],[ "not-current", ["inflight","waiting","waiting"]])

if __name__=="__main__":
    unittest.main()
