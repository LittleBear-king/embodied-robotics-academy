from itertools import product
from fractions import Fraction
import unittest

from model import load,audit,compare,MATCH

D=load()
C,R=D["contract"],D["runs"]
V,T=R["vm"],R["container"]

class TestModel(unittest.TestCase):
    def test_fixed(self):
        self.assertEqual(audit(C,V),("qualified",((8,1,1),12,36,72,15,Fraction(9,2))))
        self.assertEqual(audit(C,T),("qualified",((8,1,1),4,24,48,24,Fraction(3))))
        self.assertEqual(audit(C,R["fast_but_incomplete"]),("ineligible",(5,0,5)))
        self.assertEqual(audit(C,R["wrong_scope"]),("incomparable:scope",None))
        self.assertEqual(compare(C,V,T),"tradeoff")
        self.assertEqual(compare(C,V,V),"tie")
        self.assertEqual(compare(C,V,dict(V,disk=99)),"left_dominates")
        for k in MATCH:
            self.assertEqual(audit(C,dict(V,**{k:"other"})),("incomparable:"+k,None))
        for changes in ({"jobs":[]},{"jobs":[False]*10},{"jobs":[101]*10},
                        {"cpu":True},{"ready":101}):
            with self.assertRaises(ValueError):
                audit(C,dict(V,**changes))

    def test_jobs(self):
        for jobs in product((None,0,2,3),repeat=4):
            for deadline, minimum in product(range(4),range(1,5)):
                c=dict(C,demand=4,deadline=deadline,min_good=minimum)
                r=dict(V,demand=4,jobs=list(jobs))
                selected=[j for j in jobs if type(j) is int]
                late=sum(j>deadline for j in selected)
                good=len(selected)-late
                counts=(good,late,4-len(selected))
                expected=("qualified",(counts,12,36,72,15,Fraction(36,good))) if good>=minimum else ("ineligible",counts)
                self.assertEqual(audit(c,r),expected)

    def test_ranking(self):
        for delta in product((-1,0,1),repeat=4):
            r=dict(V,**{k:V[k]+v for k,v in zip(("ready","cpu","memory","disk"),delta)})
            left=all(v>=0 for v in delta)
            right=all(v<=0 for v in delta)
            expected="tie" if left and right else "left_dominates" if left else "right_dominates" if right else "tradeoff"
            self.assertEqual(compare(C,V,r),expected)

if __name__=="__main__":
    unittest.main()
