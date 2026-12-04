from itertools import permutations,product
import unittest
from model import replay,load


class Cases(unittest.TestCase):
    def test_fixed(self):
        for f in load():
            with self.subTest(case=f["name"]):
                r=replay(f)
                self.assertEqual([r[k] for k in ("generation","exists","active","value","observed")],f["expect"])
                if "tail" in f:
                    self.assertEqual([t[2] for t in r["trace"]][-len(f["tail"]):],f["tail"])

    def test_release_grid(self):
        for removals,approved in product(product((False,True),repeat=3),(False,True)):
            owners="abc"
            for order in permutations(owners):
                events=[["create",1,None]]+[["attach",1,k] for k in order]
                events += [["write",1,["a","mark"]]]
                events += [["detach",1,k] for k,done in zip(owners,removals) if done]
                events += [["retire",1,"owner-confirmed" if approved else "unconfirmed"]]
                r=replay(dict(events=events))
                retained=[k for k,done in zip(owners,removals) if not done]
                keep=bool(retained) or not approved
                self.assertEqual((r["active"],r["exists"],r["value"]),
                                 (retained,keep,"mark" if keep else None))

    def test_old_ops(self):
        seed=[["create",1,None],["retire",1,"owner-confirmed"],["create",2,None],["attach",2,"a"]]
        for op in ("attach","write","read","detach","retire"):
            r=replay(dict(events=seed+[[op,1,"owner-confirmed"]]))
            self.assertEqual(r["trace"][-1][2],"wrong-generation")
            self.assertEqual((r["generation"],r["active"],r["exists"]),(2,["a"],True))


if __name__=="__main__":
    unittest.main()
