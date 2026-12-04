import unittest
from itertools import product
from model import fixture,simulate

class TestCow(unittest.TestCase):
    def test_fixed(self):
        f=fixture()
        for mode,unique,pss,private in (("control",16384,8192,0),("write",28672,14336,12288)):
            r=simulate(f["page_bytes"],f["initial"],f[mode])
            self.assertEqual(r["unique"],unique)
            self.assertEqual(r["roles"]["parent"]["values"],f["initial"])
            for x in r["roles"].values():
                self.assertEqual((x["rss"],x["pss"],x["private"]),(16384,pss,private))
        self.assertEqual(r["history"],[(0,True),(1,True),(1,False),(3,True)])
        self.assertEqual(r["roles"]["child"]["values"],[17,102,41,303])
        for bad in ([[True,7]],[[4,0]],[[-1,0]],[[0,False]]):
            with self.assertRaises(ValueError):
                simulate(4096,f["initial"],bad)

    def test_grid(self):
        actions=list(product(range(3),range(2)))
        for n in range(5):
            for log in product(actions,repeat=n):
                r=simulate(5,[0,0,0],log)
                cho=set(index for index,_ in log)
                want=[next((v for i,v in reversed(log) if i==k),0) for k in range(3)]
                self.assertEqual(r["roles"]["child"]["values"],want)
                self.assertEqual(r["roles"]["parent"]["values"],[0,0,0])
                self.assertEqual(r["unique"],5*(3+len(cho)))
                self.assertEqual(sum(x["pss"] for x in r["roles"].values()),r["unique"])
                self.assertEqual(sum(flag for _,flag in r["history"]),len(cho))
