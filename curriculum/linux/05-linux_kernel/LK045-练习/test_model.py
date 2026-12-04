import itertools
import unittest
from model import PaperCache, report

class TestPageCache(unittest.TestCase):
    def test_examples(self):
        x=report()
        a,b=x["mixed"]["reads"]
        self.assertEqual((a["demand_bytes"],a["hit_bytes"],a["status"]),(5,2,"mixed"))
        self.assertEqual((b["hit_bytes"],b["status"]),(5,"full_hit"))
        self.assertEqual([r["slices"][0]["kind"] for r in x["pending"]["reads"]],["pending_miss","ready_hit"])
        self.assertEqual([r["demand_bytes"] for r in x["eof"]["reads"]],[1,0,0,0])
        self.assertEqual([r["status"] for r in x["epoch"]["reads"]],["full_miss","full_hit"])
        self.assertEqual(x["eviction"]["reads"][-1]["status"],"full_miss")

    def test_range_matrix(self):
        n=0
        for width,size,mask,start,count in itertools.product((2,3),(0,5,7),range(16),range(9),range(8)):
            m=PaperCache(width,8,{("o",1):size})
            ready=set()
            for page in range((size+width-1)//width):
                if mask & (1<<page):
                    m.prefetch("o",1,page,True)
                    ready.add(page)
            expected=[pos for pos in range(size) if start<=pos<start+count]
            missing={pos//width for pos in expected if pos//width not in ready}
            out=m.read("o",1,start,count)
            self.assertEqual(out["demand_bytes"],len(expected))
            self.assertEqual(out["hit_bytes"],sum(pos//width in ready for pos in expected))
            self.assertEqual(out["demand_loads"],len(missing))
            n+=1
        self.assertEqual(n,6912)

    def test_denominators(self):
        a,b=(report()[key]["reads"] for key in ("same_hit_bytes_A","same_hit_bytes_B"))
        for c in a,b:
            self.assertEqual(sum(r["hit_bytes"] for r in c),4)
            self.assertEqual(sum(r["demand_bytes"] for r in c),8)
        self.assertEqual(sum(r["status"]=="full_hit" for r in a),1)
        self.assertEqual(sum(r["status"]=="full_hit" for r in b),0)
        self.assertEqual(sum(r["demand_loads"] for r in a),1)
        self.assertEqual(sum(r["demand_loads"] for r in b),2)

    def test_lru_ready(self):
        m=PaperCache(4,2,{("o",1):20})
        m.prefetch("o",1,0,True)
        m.prefetch("o",1,1,True)
        m.read("o",1,0,1)
        m.prefetch("o",1,2,True)
        self.assertEqual([p for _,_,p,_ in m.snapshot()],[0,2])
        m.prefetch("o",1,0,False)
        self.assertEqual(m.read("o",1,0,1)["status"],"full_hit")

    def test_encounter_order(self):
        m=PaperCache(4,1,{("o",1):12})
        m.prefetch("o",1,1,True)
        r=m.read("o",1,2,5)
        self.assertEqual([x["kind"] for x in r["slices"]],["absent_miss","absent_miss"])
        self.assertEqual(m.snapshot(),[["o",1,1,"demand_ready"]])

    def test_bad_requests(self):
        m=PaperCache(4,2,{("o",1):10})
        before=m.snapshot()
        for args in [("o",1,-1,3),("o",1,True,3),("o",2,1,3)]:
            with self.assertRaises(ValueError):
                m.read(*args)
            self.assertEqual(m.snapshot(),before)
        with self.assertRaisesRegex(ValueError,"prefetch"):
            m.prefetch("o",1,3,False)

if __name__=="__main__":
    unittest.main()
