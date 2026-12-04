import itertools
import unittest
from model import PaperIRQ, report

class TestIRQ(unittest.TestCase):
    def test_examples(self):
        x=report()
        m=x["masked_progress"]
        self.assertEqual(m["returns"],["masked","latched","sync_entry","blocked","unmasked","e1","e1"])
        self.assertEqual(m["waits"]["e1"],{"arrival_to_entry":4,"entry_to_worker":3,"arrival_to_worker":7})
        self.assertEqual(m["state"]["sync"]["i1"]["at"],2)
        p=x["same_sources"]
        self.assertEqual([m["state"] for m in p["state"]["external"].values()],["done","done","dropped"])
        self.assertEqual(p["waits"]["e3"],dict.fromkeys(("arrival_to_entry","entry_to_worker","arrival_to_worker")))
        self.assertEqual(x["queued_vs_done"]["state"]["external"]["e1"]["state"],"deferred")
        self.assertEqual(x["no_checkpoint"]["state"]["external"]["e1"]["state"],"pending")
        self.assertEqual(len(x["sync_repeat_instruction"]["state"]["sync"]),2)

    def test_mask_capacity_grid(self):
        n=0
        for cap,count,mask,tries in itertools.product(range(1,5),range(7),(False,True),range(7)):
            q=PaperIRQ(cap)
            q.step(0,"mask",mask)
            for i in range(count):
                q.step(1,"irq",str(i),"s")
            for i in range(tries):
                q.step(2,"checkpoint")
            admitted=min(cap,count)
            entered=0 if mask else min(tries,admitted)
            self.assertEqual(len(q.irq_queue),admitted-entered)
            self.assertEqual(len(q.work_queue),entered)
            self.assertEqual(sum(e["state"]=="dropped" for e in q.external.values()),count-admitted)
            n+=1
        self.assertEqual(n,392)

    def test_sync_does_not_service_irq(self):
        q=PaperIRQ(1)
        q.step(1,"mask",True)
        q.step(1,"irq","a","e")
        for i in range(6):
            q.step(i+1,"sync",str(i),"pc","page")
        self.assertEqual(q.irq_queue,["a"])
        self.assertFalse(q.work_queue)
        self.assertEqual(len(q.sync),6)

    def test_mask_and_worker_are_separate(self):
        q=PaperIRQ(1)
        q.step(0,"irq","a","scale")
        q.step(1,"checkpoint")
        q.step(1,"mask",True)
        self.assertEqual(q.step(1,"worker"),"a")
        self.assertEqual(q.external["a"]["state"],"done")

    def test_wrong_identity_no_mutation(self):
        q=PaperIRQ(1)
        q.step(1,"irq","a","src")
        before=q.state()
        for op in ((0,"checkpoint"),(2,"irq","a","src"),(2,"sync","", "pc","k"),
                   (2,"mask",0),(2,"worker","extra")):
            with self.assertRaises(ValueError):
                q.step(*op)
            self.assertEqual(q.state(),before)

    def test_reuse_of_slot_is_not_identity(self):
        q=PaperIRQ(1)
        q.step(0,"irq","a","src")
        q.step(1,"checkpoint")
        q.step(1,"irq","b","src")
        q.step(2,"checkpoint")
        self.assertEqual(q.step(2,"worker"),"a")
        self.assertEqual(q.step(3,"worker"),"b")
        self.assertEqual(q.waits()["b"]["arrival_to_worker"],2)

if __name__ == "__main__":
    unittest.main()
