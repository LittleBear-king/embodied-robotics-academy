from itertools import combinations, permutations, product
import unittest
from model import fixture, replay

class ReplayTest(unittest.TestCase):
    def setUp(self):
        f=fixture()
        self.b=f["base"]
        self.c=f["cases"]

    def test_reference(self):
        losses=[0,1,2,0]
        picked=[5,None,4,4]
        for i,s in enumerate(["orderly","loss","bounce","unknown"]):
            result=replay(self.b,self.c[s])
            self.assertEqual(result["losses_since_new_read"],losses[i])
            self.assertEqual(result["picked"],picked[i])
            self.assertEqual(result["orderly_exits"],int(s=="orderly"))

    def test_committed_prefix_independent(self):
        stage=("offer","file","entry")
        for plan in permutations(stage+("loss","resume")):
            if plan.index("loss")>plan.index("resume"):
                continue
            for bits in product([False,True],repeat=3):
                seq=[k for k in plan if k in {"loss","resume"} or bits[stage.index(k)]]
                ev=[("start",1,0)]
                for i,k in enumerate(seq,1):
                    ev.append(("start",2,i) if k=="resume" else (k,1 if k=="loss" else 5,i))
                ev.append(("read",5,len(seq)+1))
                pre=seq[:seq.index("loss")]
                post=seq[seq.index("resume")+1:]
                complete=any(tuple(s[i] for i in inds)==stage
                             for s in (pre,post) for inds in combinations(range(len(s)),3))
                self.assertEqual(replay(self.b,ev)["picked"]==5,complete)

    def test_receipts_not_cross_epochs(self):
        ev=[("start",1,0),("offer",5,1),("file",5,2),("loss",1,3),
            ("start",2,4),("entry",5,5),("read",5,6),("read",4,7)]
        self.assertEqual(replay(self.b,ev)["picked"],4)
        self.assertEqual(replay(self.b,ev)["durable"],[4])

    def test_read_not_persistence(self):
        ev=[("start",1,0),("offer",5,1),("file",5,2),("entry",5,3),
            ("loss",1,4),("start",2,5)]
        self.assertEqual(replay(self.b,ev)["durable"],[4,5])
        self.assertIsNone(replay(self.b,ev)["picked"])
        self.assertEqual(replay(self.b,ev+[("read",5,6)])["picked"],5)

    def test_exit_without_drain(self):
        ev=[("start",1,0),("intent",1,1),("exit",1,2),("start",2,3),("read",4,4)]
        self.assertEqual(replay(self.b,ev)["orderly_exits"],0)
        self.assertEqual(replay(self.b,ev)["losses_since_new_read"],0)

    def test_invalid_identity_time(self):
        x=replay(self.b,[("start",1,0),("loss",2,1),("read",4,2)])
        self.assertEqual(x["losses_since_new_read"],0)
        self.assertEqual(x["rejected"],1)
        with self.assertRaises(ValueError):
            replay(self.b,[("start",1,1),("start",1,2)])
        with self.assertRaises(ValueError):
            replay(self.b,[("start",1,1),("loss",1,1)])
