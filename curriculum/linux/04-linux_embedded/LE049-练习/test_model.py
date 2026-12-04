from itertools import product
import unittest
from model import report,Monitor,age_class

def sample(now,seq,lo=None,hi=None,era="A",clock="T",mode="angle",value=7):
    return (now,"sample",era,seq,now if lo is None else lo,now if hi is None else hi,
            clock,mode,value)

class StateTests(unittest.TestCase):
    def test_baseline(self):
        r=report()
        self.assertEqual([x["publish"] for x in r if x["publish"]], [("A",2,5),("B",2,8)])
        self.assertEqual((r[5]["state"],r[6]["reason"],r[10]["reason"]),
                         ("degraded","not_new","wrong_era"))
    def test_age_oracle(self):
        for now,lo,hi in product(range(12),repeat=3):
            instants=list(range(lo,hi+1))
            if not instants or any(x>now for x in instants):
                expected="bad_time"
            else:
                ages=[now-x for x in instants]
                expected="fresh" if all(a<=4 for a in ages) else (
                    "old" if all(a>4 for a in ages) else "uncertain")
            self.assertEqual(age_class(now,lo,hi),expected)
    def test_no_fabrication(self):
        kinds=("tick","bad_mode","duplicate","valid")
        for world in product(kinds,repeat=5):
            m=Monitor()
            m.ingest((0,"connect","A"))
            fresh=[]
            emitted=[]
            for i,kind in enumerate(world,1):
                if kind=="valid":
                    fresh.append(("A",i,7))
                    event=sample(i,i)
                elif kind=="tick":
                    event=(i,"tick")
                elif kind=="bad_mode":
                    event=sample(i,i,mode="other")
                else:
                    event=sample(i,fresh[-1][1] if fresh else -1,clock="T" if fresh else "wrong")
                out=m.ingest(event)
                if out["publish"] is not None:
                    emitted.append(out["publish"])
                    self.assertEqual(kind,"valid")
            self.assertEqual(emitted,fresh[1:])
    def test_expired_recovery_keeps_watermark(self):
        m=Monitor()
        for e in ((0,"connect","A"),sample(1,1),(8,"tick")):
            m.ingest(e)
        self.assertEqual(m.ingest(sample(8,1))["reason"],"not_new")
        self.assertEqual(m.ingest(sample(8,2))["state"],"recovering")
        self.assertEqual(m.ingest(sample(9,3))["publish"],("A",3,7))
    def test_time_order_and_future(self):
        m=Monitor()
        m.ingest((1,"connect","A"))
        m.ingest(sample(4,1,2,4))
        self.assertEqual(m.ingest(sample(5,2,3,5))["reason"],"capture_order_uncertain")
        self.assertEqual(m.ingest(sample(5,2,5,6))["reason"],"bad_time")
        self.assertEqual(m.ingest((3,"tick"))["reason"],"time_regression")
    def test_reconnect(self):
        m=Monitor()
        for e in ((0,"connect","A"),sample(1,5),(2,"disconnect"),(2,"connect","B")):
            m.ingest(e)
        self.assertEqual(m.ingest(sample(2,6,era="A"))["reason"],"wrong_era")
        self.assertEqual(m.ingest(sample(3,1,era="B"))["state"],"recovering")
        self.assertEqual(m.ingest((4,"connect","A"))["reason"],"reused_era")
