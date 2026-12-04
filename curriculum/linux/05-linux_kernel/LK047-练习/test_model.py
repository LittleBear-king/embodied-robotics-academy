import itertools
import unittest
from model import PaperQueue, report

class TestBlock(unittest.TestCase):
    def test_examples(self):
        x=report()
        a=x["merged_partial"]
        self.assertTrue(a[1]["response"]["ok"]["merged"])
        self.assertEqual(a[3]["response"]["ok"]["retired"],["a"])
        self.assertEqual(a[-1]["state"]["delivered"]["b"],{"state":"ok","served":3,"at":7,"wait":3,"device_span":3})
        b=x["full_and_reuse"]
        self.assertEqual(b[3]["response"],{"rejected":"issue"})
        self.assertEqual(b[3]["state"],b[2]["state"])
        self.assertEqual(b[6]["response"],{"rejected":"receipt identity"})
        self.assertEqual(b[6]["state"],b[5]["state"])
        c=x["partial_error"][-1]["state"]["delivered"]
        self.assertEqual(c["a"]["state"],"ok")
        self.assertEqual((c["b"]["state"],c["b"]["served"]),("error",1))
        self.assertEqual(x["merge_gates"][-1]["state"]["wait"],[["a"],["b"],["c"],["d"]])
        self.assertEqual(x["depth_two"][4]["response"]["ok"]["retired"],["b"])

    def test_merge_grid(self):
        n=0
        for limit,left,right,gap,d0,d1 in itertools.product(range(2,7),range(1,5),range(1,5),
                                                                 range(-1,3),"RW","RW"):
            if max(left,right)>limit:
                continue
            q=PaperQueue(1,limit)
            q.step(0,"arrive","a",d0,10,left)
            q.step(1,"arrive","b",d1,10+left+gap,right)
            self.assertEqual(q.wait,[["a","b"]] if gap==0 and d0==d1 and left+right<=limit else [["a"],["b"]])
            n+=1
        self.assertEqual(n,976)

    def test_fragment_grid(self):
        n=0
        for a,b in itertools.product(range(1,5),repeat=2):
            for credited in range(1,a+b+1):
                q=PaperQueue(1,8)
                q.step(0,"arrive","a","W",0,a)
                q.step(0,"arrive","b","W",a,b)
                q.step(1,"issue")
                q.step(2,"progress",0,1,credited)
                if credited<a+b:
                    q.step(3,"fail",0,1)
                for p,low,high in (("a",0,a),("b",a,a+b)):
                    want=sum(i<credited for i in range(low,high))
                    self.assertEqual(q.delivered[p]["served"],want)
                    self.assertEqual(q.delivered[p]["state"],"ok" if want==high-low else "error")
                self.assertFalse(q.flight)
                n+=1
        self.assertEqual(n,80)

    def test_bad_progress_no_mutation(self):
        q=PaperQueue(1,8)
        q.step(0,"arrive","a","R",0,2)
        q.step(1,"issue")
        before=q.state()
        for op in ((2,"progress",0,1,0),(2,"progress",0,1,3),(2,"progress",0,2,1),
                   (0,"progress",0,1,1),(2,"arrive","a","W",0,2),(2,"fail",True,1)):
            with self.assertRaises(ValueError):
                q.step(*op)
            self.assertEqual(q.state(),before)

    def test_distinct_arrivals_share_issue(self):
        q=PaperQueue(1,4)
        q.step(0,"arrive","a","R",0,1)
        q.step(3,"arrive","b","R",1,1)
        q.step(5,"issue")
        q.step(8,"progress",0,1,2)
        self.assertEqual((q.delivered["a"]["wait"],q.delivered["b"]["wait"]),(5,2))
        self.assertEqual((q.delivered["a"]["device_span"],q.delivered["b"]["device_span"]),(3,3))

    def test_no_merge_after_issue(self):
        q=PaperQueue(2,8)
        q.step(0,"arrive","a","R",0,2)
        q.step(1,"issue")
        self.assertFalse(q.step(1,"arrive","b","R",2,2)["merged"])
        self.assertEqual(q.step(2,"issue")["tag"],1)

if __name__=="__main__":
    unittest.main()
