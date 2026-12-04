from itertools import product
import unittest
from model import load,replay

D=load()
P,E=D["policy"],D["events"]

class Tests(unittest.TestCase):
    def test_fixed(self):
        self.assertEqual(replay(P,E),(["accepted","deny:budget","accepted","deny:budget",
                                      "finished","quiet","quiet","paper_resumed","deny:budget"],
                                      {"c":2},True))
    def test_boundaries(self):
        good=E[:8]+[["offer","e","normal",2]]
        self.assertEqual(replay(P,good)[0][-2:],["paper_resumed","accepted"])
        self.assertEqual(replay(P,good)[1:],({"c":2,"e":2},False))
        self.assertEqual(replay(P,E[:6]+[E[7]])[0][-1],"unproven:resume")
        self.assertEqual(replay(P,E[:3]+[["offer","n","normal",1]])[0][-1],"deny:protect")
        self.assertEqual(replay(P,E[:7]+[["offer","x","essential",1],E[7]])[0][-1],"unproven:resume")
        for event in (["offer","x","normal",True],["finish","unknown","",0]):
            with self.assertRaises(ValueError):
                replay(P,[event])
    def test_grid(self):
        for total,reserve,a,b,k in product(range(3,8),range(1,3),range(1,8),range(1,8),range(4)):
            p=dict(P,total=total,reserve=reserve,quiet_limit=0)
            x=a<=total-reserve
            y=b<=total-(a if x else 0)
            rows=[["offer","a","normal",a],["offer","b","essential",b]]
            rows += [["finish",n,"",0] for n,ok in (("a",x),("b",y)) if ok]
            rows += [["observe","","",0]]*k+[["resume","","",0]]
            still=(not x or not y) and k<2
            expected="paper_resumed" if (not x or not y) and k>=2 else "unproven:resume"
            log,active,restricted=replay(p,rows)
            self.assertEqual(log[:2],["accepted" if yes else "deny:budget" for yes in (x,y)])
            self.assertEqual((log[-1],active,restricted),(expected,{},still))

if __name__=="__main__":
    unittest.main()
