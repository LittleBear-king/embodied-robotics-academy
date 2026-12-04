from itertools import product
import unittest
from model import report,examples,load


class Cases(unittest.TestCase):
    def test_examples(self):
        for f,c in examples():
            with self.subTest(case=f["name"]):
                r=report(c)
                fields=["status","entered","missing","named_exits","paired_ticks"]
                self.assertEqual([r[k] for k in fields if k in r],f["expect"])

    def test_window_grid(self):
        base=load()["base"]
        spans=[(1,4,True),(5,7,False),(8,12,True),(13,14,False),(15,20,True)]
        for start,end in product(range(22),repeat=2):
            if start>=end:
                continue
            chosen=[(i,a,b,k) for i,(a,b,k) in enumerate(spans,1) if a in range(start,end)]
            valid=[(a,b,k) for _,a,b,k in chosen if b in range(start,end)]
            missing=[i for i,a,b,k in chosen if b not in range(start,end)]
            r=report({**base,"window":[start,end],"rows":base["rows"][::-1]})
            self.assertEqual([r["entered"],r["missing"],r["named_exits"],r["paired_ticks"]],
                             [len(chosen),missing,sum(k for _,_,k in valid),sum(b-a for a,b,_ in valid)])

    def test_categories(self):
        r=report(load()["base"])
        self.assertEqual(r["reasons"],{"io":1,"mmio":1,"halt":1,"interrupt":1,"error":1})


if __name__=="__main__":
    unittest.main()
