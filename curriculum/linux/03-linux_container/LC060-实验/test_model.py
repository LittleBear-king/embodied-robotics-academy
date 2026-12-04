from itertools import product
import unittest
from model import load,replay


class Checks(unittest.TestCase):
    def test_examples(self):
        for f in load():
            with self.subTest(case=f["name"]):
                r=replay(f)
                self.assertEqual([a[2] for a in r["trace"]],f["expected"])
                self.assertEqual([a[0] for a in r["proposals"]],f["proposed"])
                self.assertEqual(r["external"],0)

    def test_guard_matrix(self):
        options=((7,8),("blue","green",None),("ready","unknown","no"),
                 ("ours","free","other"),(False,True),(False,True),(0,1,2),(False,True))
        for g,a,d,n,s,c,u,p in product(*options):
            if p and not u:
                continue
            r=replay(dict(used=u,pending=p,rounds=[[g,a,d,n,s,c,"none"]]))
            permit=(g==8 and not s and not c and not p and u<2
                    and d=="ready" and a is not None and n!="other" and (a,n)!=("blue","ours"))
            self.assertEqual(bool(r["proposals"]),permit)
            self.assertEqual(r["external"],0)

    def test_cancel_and_release(self):
        r=replay(dict(used=1,pending=True,rounds=[
            [8,"green","ready","free",False,True,"not-applied"],
            [8,"green","ready","free",False,False,"none"]]))
        self.assertEqual([a[2] for a in r["trace"]],["released","cancelled"])
        self.assertEqual(r["proposals"],[])


if __name__=="__main__":
    unittest.main()
