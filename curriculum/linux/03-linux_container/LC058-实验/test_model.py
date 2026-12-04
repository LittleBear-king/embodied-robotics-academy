from itertools import permutations
import unittest
from model import examples, load,replay


class Cases(unittest.TestCase):
    def test_fixed(self):
        for c,rows in examples():
            with self.subTest(case=c["name"]):
                r=replay(8,c["end"],c.get("cp"),rows)
                self.assertEqual([r["status"]]+([r["confirmed_through"],r["state"]]
                                                if "state" in r else []),c["expect"])
                self.assertEqual(r["outputs"],0)

    def test_all_orders_and_overlap(self):
        rows=load()["base"]
        for order in permutations(rows):
            r=replay(8,6,[3,["blue",None,1,1]],order+(rows[2],))
            self.assertEqual([r["status"],r["state"],r["outputs"]],["equal",["blue","blue",2,None],0])
            self.assertEqual([p[0] for p in r["phases"]],list(range(1,7)))

    def test_fences(self):
        rows=load()["base"]
        statuses=["open","open","open","pending-receipt","open","pending-receipt","equal"]
        for n in range(7):
            r=replay(8,n,None,rows)
            self.assertEqual((r["status"],r["confirmed_through"],r["outside"]),
                             (statuses[n],n,list(range(n+1,7))))


if __name__=="__main__":
    unittest.main()
