import itertools
import unittest
from model import PaperIO, report

class TestDirect(unittest.TestCase):
    def test_examples(self):
        r=report()
        d=r["direct_then_buffered"]
        self.assertEqual([a["route"] for a in d["rows"]],["direct","buffered_intent","buffered_intent","direct"])
        self.assertEqual([a["hit_bytes"] for a in d["rows"]],[None,0,8,None])
        self.assertEqual(d["cache"],[1,2])
        f=r["fall_back"]["rows"]
        self.assertEqual([a["route"] for a in f],["buffered_fallback","buffered_fallback","direct"])
        self.assertEqual([a["violations"] for a in f],[["memory"],["offset","length"],[]])
        self.assertEqual([a["hit_bytes"] for a in f],[0,3,None])
        self.assertEqual(r["reject"]["rows"][0]["violations"],["memory","offset","length"])
        self.assertEqual(r["reject"]["rows"][1]["hit_bytes"],0)
        self.assertEqual(r["unknown_contract"]["rows"][0]["route"],"unknown_contract")
        self.assertEqual(r["known_unsupported"]["rows"][0]["route"],"unsupported")
        self.assertEqual(r["unknown_outcome"]["rows"][0]["route"],"unknown_alignment_outcome")

    def test_short_and_eof(self):
        s=report()["short_return"]["rows"]
        self.assertEqual([r["delivered"] for r in s],[3,2,2,8,0])
        self.assertEqual(s[2]["processed_window"],[8,10])
        self.assertEqual(s[3]["hit_bytes"],4)
        self.assertIsNone(s[4]["hit_bytes"])

    def test_alignment_grid(self):
        n=0
        for memory,offset,length,policy in itertools.product(range(16),range(10),range(1,11),
                                                                  ("reject","fallback","unknown")):
            m=PaperIO(32,4,(8,3,5),policy)
            # Compare against enumerated legal multiples rather than modulo.
            flags=[k for k,val,step in (("memory",memory,8),("offset",offset,3),("length",length,5))
                   if val not in range(0,33,step)]
            result=m.read("direct",memory,offset,length)
            self.assertEqual(result["violations"],flags)
            self.assertEqual(result["route"],"direct" if not flags else {
                "reject":"rejected_alignment","fallback":"buffered_fallback","unknown":"unknown_alignment_outcome"}[policy])
            n+=1
        self.assertEqual(n,4800)

    def test_window_and_cache_independent(self):
        m=PaperIO(10,4,(8,4,4),"reject")
        for i in range(3):
            self.assertEqual(m.read("direct",16,0,8)["delivered"],8)
            self.assertEqual(m.cache,set())
        m.read("buffered",0,4,1)
        self.assertEqual(m.cache,{1})
        self.assertIsNone(m.read("direct",16,4,4)["hit_bytes"])
        self.assertEqual(m.cache,{1})

    def test_bad_contract_no_mutation(self):
        for a in ((0,4,4),(8,0,4),(4,4,False)):
            with self.assertRaises(ValueError):
                PaperIO(10,4,a,"reject")
        m=PaperIO(10,4,(8,4,4),"reject")
        for a in (("buffered",0,0,4,5),("direct",1,0,4,0),("direct",1,-1,4),("buffered",True,0,4)):
            with self.assertRaises(ValueError):
                m.read(*a)
            self.assertFalse(m.cache)

    def test_unpainted_zero(self):
        m=PaperIO(10,4,None,"unknown")
        self.assertEqual(m.read("direct",0,0,0)["route"],"empty")
        self.assertEqual(m.read("direct",0,12,4)["route"],"unknown_contract")
        s=PaperIO(10,4,(4,4,4),"reject").read("direct",0,12,4)
        self.assertEqual((s["route"],s["delivered"]),("direct",0))

if __name__=="__main__":
    unittest.main()
