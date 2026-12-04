import itertools
import unittest
from model import PaperThread, report

class TestThreadIRQ(unittest.TestCase):
    def test_examples(self):
        r=report()
        c=r["coalesced"][-1]["state"]
        self.assertEqual((c["wakes"],c["coalesced"],len(c["done"])),(1,1,2))
        self.assertEqual(c["done"],{"A":{"run":1,"done_at":7,"start_delay":4,"work_span":2},
                                    "B":{"run":1,"done_at":8,"start_delay":3,"work_span":3}})
        self.assertFalse(r["no_thread_responsibility"][-1]["state"]["pending"])
        self.assertEqual(r["only_wake_seen"][-1]["state"]["pending"],["A","B"])
        self.assertFalse(r["only_wake_seen"][-1]["state"]["done"])

    def test_epochs_and_finish(self):
        r=report()
        a=r["arrival_while_active"]
        self.assertEqual(a[3]["result"],{"rejected":"start"})
        self.assertEqual(a[4]["result"],{"rejected":"work identity"})
        self.assertEqual(a[8]["result"],{"rejected":"run identity"})
        self.assertEqual(a[-1]["state"]["done"]["B"]["run"],2)
        self.assertEqual(r["finish_guard"][2]["result"],{"rejected":"unfinished items"})
        self.assertEqual(r["finish_guard"][-1]["result"],{"rejected":"run identity"})

    def test_kind_grid(self):
        n=0
        kinds=("unowned","unknown","handled","wake")
        for seq in itertools.product(kinds,repeat=4):
            q=PaperThread()
            for i,k in enumerate(seq):
                q.step(i,"primary",str(i),k)
            ids=[str(i) for i,k in enumerate(seq) if k=="wake"]
            self.assertEqual(q.pending,ids)
            self.assertEqual(q.wakes,int(bool(ids)))
            self.assertEqual(q.coalesced,max(0,len(ids)-1))
            if ids:
                q.step(4,"start")
                for k in ids:
                    q.step(5,"done",1,k)
                q.step(6,"finish",1)
            self.assertEqual(sorted(q.done),ids)
            n+=1
        self.assertEqual(n,256)

    def test_all_arrival_cuts(self):
        for cut in range(5):
            q=PaperThread()
            for i in range(cut+1):
                q.step(0,"primary",str(i),"wake")
            q.step(1,"start")
            for i in range(cut+1,6):
                q.step(2,"primary",str(i),"wake")
            for i in range(cut+1):
                q.step(3,"done",1,str(i))
            q.step(3,"finish",1)
            q.step(4,"start")
            for i in range(cut+1,6):
                q.step(4,"done",2,str(i))
            q.step(4,"finish",2)
            self.assertEqual(q.wakes,2)
            self.assertEqual(q.coalesced,4)
            self.assertEqual([q.done[str(i)]["run"] for i in range(6)],[1]*(cut+1)+[2]*(5-cut))

    def test_invalid_unchanged(self):
        q=PaperThread()
        q.step(1,"primary","x","wake")
        q.step(2,"start")
        s=q.state()
        for row in ((1,"finish",1),(3,"done",True,"x"),(3,"done",1,"y"),
                    (3,"primary","x","wake"),(3,"finish",1)):
            with self.assertRaises(ValueError):
                q.step(*row)
            self.assertEqual(q.state(),s)

    def test_no_empty_start(self):
        q=PaperThread()
        with self.assertRaisesRegex(ValueError,"start"):
            q.step(0,"start")
        self.assertEqual(q.next_run,1)

if __name__=="__main__":
    unittest.main()
