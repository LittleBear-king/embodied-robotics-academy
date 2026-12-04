import unittest
from lab import pack, rows, proxy_nll
class Boundaries(unittest.TestCase):
    def test_exhaustive(self):
        from itertools import product
        for lens in product(range(4),repeat=3):
            t=pack([["点"]*n for n in lens]); r=rows(t)
            self.assertEqual(sum(x["target"] is not None for x in r),sum(lens)+3)
            for i,x in enumerate(r):
                self.assertEqual(x["visible"],list(range(i-x["pos"],i+1)))
                self.assertEqual(x["target"],None if x["input"]=="<E>" else t[i+1].text)
    def test_no_cross_prediction(self):
        t=pack([["甲"],["乙"]])
        self.assertIsNone(rows(t)[2]["target"])
        self.assertEqual(rows(t,False)[2]["target"],"<B>")
    def test_context_vs_supervision(self):
        a=pack([["红"],["甲"]]); b=pack([["蓝"],["甲"]])
        self.assertEqual(proxy_nll(a,True),proxy_nll(b,True))
        self.assertNotEqual(proxy_nll(a,False),proxy_nll(b,False))
        self.assertEqual([x["target"] for x in rows(a)],[x["target"] for x in rows(a,True,False)])
    def test_window(self):
        t=pack([["甲","乙"]])
        self.assertEqual(rows(t,window=2)[2]["visible"],[1,2])
    def test_empty(self):
        self.assertEqual(rows(pack([])),[])
        self.assertEqual([x["target"] for x in rows(pack([[]]))],["<E>",None])
if __name__=="__main__": unittest.main()
