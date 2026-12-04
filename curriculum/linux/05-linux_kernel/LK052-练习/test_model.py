import itertools
import unittest
from model import PaperLine, report

class TestLifecycle(unittest.TestCase):
    def test_drain(self):
        rows=report()["drain"]
        self.assertEqual(rows[6]["result"],{"rejected":"admission"})
        self.assertEqual([rows[i]["result"] for i in (7,9,11)],[{"rejected":"undrained"}]*3)
        self.assertEqual(rows[-2]["state"]["owners"]["A"]["events"]["x"]["state"],"retired")
        self.assertEqual(rows[-1]["state"]["owners"],{})

    def test_shared_and_generation(self):
        x=report()
        self.assertEqual(x["shared"][-1]["state"]["owners"]["B"]["events"]["same"]["state"],"retired")
        self.assertNotIn("A",x["shared"][-1]["state"]["owners"])
        self.assertEqual(x["generation"][-2]["result"],{"rejected":"generation"})
        self.assertEqual(x["generation"][-1]["state"]["owners"]["A"]["gen"],2)
        self.assertIn("x",x["generation"][-1]["state"]["owners"]["A"]["events"])

    def test_stage_permutations(self):
        seq=(("enter",),("ack",),("finish",True),("worker_start",),("worker_finish",))
        n=0
        for series in itertools.permutations(seq):
            q=PaperLine()
            for args in ((0,"register","A"),(0,"open","A",1),(0,"arrive","A",1,"e")):
                q.step(*args)
            had_error=False
            for op,*extra in series:
                before=q.state()
                try:
                    q.step(1,op,"A",1,"e",*extra)
                except ValueError:
                    self.assertEqual(q.state(),before)
                    had_error=True
            self.assertEqual(not had_error,series==seq)
            self.assertEqual(q.owners["A"]["events"]["e"]["state"]=="retired",series==seq)
            n+=1
        self.assertEqual(n,120)

    def test_release_matrix(self):
        chain=(("enter",),("ack",),("finish",True),("worker_start",),("worker_finish",))
        for n in range(6):
            for when in range(n+1):
                q=PaperLine()
                for args in ((0,"register","A"),(0,"open","A",1),(0,"arrive","A",1,"e")):
                    q.step(*args)
                for i in range(n+1):
                    if when==i:
                        q.step(1,"close","A",1)
                    if i<n:
                        op,*extra=chain[i]
                        q.step(1,op,"A",1,"e",*extra)
                before=q.state()
                if n<5:
                    with self.assertRaisesRegex(ValueError,"undrained"):
                        q.step(2,"release","A",1)
                    self.assertEqual(q.state(),before)
                else:
                    self.assertEqual(q.step(2,"release","A",1),"release")

    def test_pending_non_deferred(self):
        x=report()["pending_drain"]
        self.assertEqual(x[4]["result"],{"rejected":"undrained"})
        self.assertEqual(x[7]["result"],{"ok":"retired"})
        self.assertFalse(x[-1]["state"]["owners"])

    def test_invalid_identity(self):
        q=PaperLine()
        q.step(0,"register","B")
        q.step(1,"open","B",1)
        q.step(1,"arrive","B",1,"e")
        s=q.state()
        for row in ((0,"close","B",1),(2,"arrive","B",1,"e"),(2,"close","B",True),
                    (2,"worker_start","B",1,"unused"),(2,"release","B",1)):
            with self.assertRaises(ValueError):
                q.step(*row)
            self.assertEqual(q.state(),s)

if __name__=="__main__":
    unittest.main()
