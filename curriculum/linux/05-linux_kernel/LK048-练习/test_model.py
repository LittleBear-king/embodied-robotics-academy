import itertools
import unittest
from model import PaperJournal, digest, recover, report

class TestJournal(unittest.TestCase):
    def test_fixed_crash_prefixes(self):
        x=report()
        for name in ("canonical","reverse_body"):
            c=x[name]
            self.assertEqual([s["view"]["status"] for s in c],["no_committed_tx"]*3+["replayed"]*3)
            self.assertEqual(c[4]["view"]["home"],{"object":11,"index":101})
            self.assertNotEqual(c[4]["home"],c[4]["view"]["home"])
        r=x["early_errors"]
        self.assertEqual([s["state"] for s in r[1:]],["rejected","accepted","rejected","accepted","accepted","accepted"])
        self.assertEqual(r[3]["view"]["home"],{"object":10,"index":100})

    def test_mutations(self):
        x=report()["mutations"]
        self.assertEqual({k:v["status"] for k,v in x.items()},{
          "missing":"incomplete_body","duplicate":"invalid_body","wrong_body_identity":"invalid_body",
          "wrong_commit_identity":"wrong_commit_identity","wrong_value":"digest_mismatch"})
        self.assertTrue(all(v["home"] is None for v in x.values()))

    def test_stage_orders_every_crash(self):
        base={"a":0,"b":0}
        goal={"a":1,"b":2}
        ops=(("persist_body","a"),("persist_body","b"),("commit",),("checkpoint","a"),("checkpoint","b"))
        n=0
        for order in itertools.permutations(ops):
            j=PaperJournal("t",base,goal)
            before_commit=True
            for op in order:
                state=(dict(j.home),dict(j.journal),j.marker)
                try:
                    j.stage(*op)
                except ValueError:
                    self.assertEqual((j.home,j.journal,j.marker),state)
                else:
                    if op[0]=="commit":
                        before_commit=False
                self.assertEqual(j.crash_view()["home"],base if before_commit else goal)
                n+=1
        self.assertEqual(n,600)

    def test_idempotent_after_each_checkpoint_subset(self):
        start={"a":0,"b":0,"c":0}
        goal={"a":2,"b":3,"c":4}
        n=0
        for mask in itertools.product((False,True),repeat=3):
            j=PaperJournal("t",start,goal)
            for k in goal:
                j.stage("persist_body",k)
            j.stage("commit")
            for k,en in zip(goal,mask):
                if en:
                    j.stage("checkpoint",k)
            again=recover("t",goal,j.crash_view()["home"],list(j.journal.values()),j.marker)
            self.assertEqual(again,{"status":"replayed","home":goal})
            n+=1
        self.assertEqual(n,8)

    def test_order_invariant_digest(self):
        a=[("t","a",1),("t","b",2)]
        self.assertEqual(digest("t",a),digest("t",list(reversed(a))))
        self.assertNotEqual(digest("t",a),digest("t",[("t","a",2),("t","b",1)]))

    def test_uncommitted_not_replayed(self):
        body=[("t","a",1),("t","b",2)]
        h={"a":0,"b":0}
        self.assertEqual(recover("t",h,h,body,None),{"status":"no_committed_tx","home":h})
        with self.assertRaisesRegex(ValueError,"value"):
            PaperJournal("t",{"a":0},{"a":True})

if __name__ == "__main__":
    unittest.main()
