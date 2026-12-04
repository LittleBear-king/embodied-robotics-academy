import itertools
import unittest
from model import PaperWriteback, report

class TestWriteback(unittest.TestCase):
    def test_thresholds(self):
        r=report()["thresholds"]
        self.assertEqual([x["state"]["unretired"] for x in r],[1,2,3,3,3,2,1])
        self.assertEqual([x["state"]["background_signal"] for x in r],[False,True,True,True,False,False,False])
        self.assertEqual([x["state"]["writer_pressure"] for x in r],[False,False,True,True,True,False,False])

    def test_redirty(self):
        r=report()["redirty"]
        self.assertEqual(r[4]["response"],{"rejected":"receipt"})
        self.assertEqual(r[3]["state"],r[4]["state"])
        self.assertEqual(r[5]["state"]["pending"],{"A":2})
        self.assertEqual(r[-1]["state"]["completed"],2)
        self.assertEqual(r[-1]["state"]["unretired"],0)

    def test_failure_and_merge(self):
        r=report()
        self.assertEqual(r["retry"][2]["state"]["pending"],{"A":1})
        self.assertEqual(r["retry"][-1]["response"],{"rejected":"receipt"})
        self.assertEqual(r["obsolete_failure"][3]["state"]["pending"],{"A":2})
        self.assertEqual(r["obsolete_failure"][3]["state"]["superseded"],1)
        self.assertEqual(r["merge"][-1]["state"]["completed"],1)
        self.assertEqual(r["merge"][-1]["state"]["superseded"],2)

    def test_finite_conservation(self):
        ops=(("dirty","A"),("dirty","B"),("submit","A"),("submit","B"),
             ("complete","A",1,True),("complete","A",1,False),("complete","B",1,True))
        n=0
        for seq in itertools.product(ops,repeat=4):
            t=PaperWriteback(1,3)
            for op in seq:
                before=t.state()
                try:
                    t.step(*op)
                except ValueError:
                    self.assertEqual(t.state(),before)
                after=t.state()
                self.assertTrue(after["conserved"])
                self.assertTrue(all(t.pending[k]>v for k,v in t.flight.items() if k in t.pending))
                n+=1
        self.assertEqual(n,9604)

    def test_same_bytes_different_phases(self):
        a,b=PaperWriteback(1,2),PaperWriteback(1,2)
        for m in (a,b):
            m.step("dirty","A")
            m.step("dirty","B")
        for key in ("A","B"):
            b.step("submit",key)
        self.assertEqual(a.state()["unretired"],b.state()["unretired"])
        self.assertTrue(a.state()["background_signal"])
        self.assertFalse(b.state()["background_signal"])
        self.assertTrue(b.state()["writer_pressure"])

    def test_ambiguous_same_generation_retry_is_model_limit(self):
        # No attempt token here. Test only the declared sequential single-receipt workflow.
        t=PaperWriteback(1,2)
        self.assertEqual(t.step("dirty","A"),1)
        self.assertEqual(t.step("submit","A"),1)
        before=t.state()
        with self.assertRaisesRegex(ValueError,"receipt"):
            t.step("complete","A",True,True)
        self.assertEqual(t.state(),before)
        t.step("complete","A",1,False)
        self.assertEqual(t.step("submit","A"),1)
        t.step("complete","A",1,True)
        self.assertEqual(t.state()["completed"],1)

if __name__=="__main__":
    unittest.main()
