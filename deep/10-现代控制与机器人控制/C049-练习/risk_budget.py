"""Exact enumeration of synthetic trajectory scenarios, no devices."""
from fractions import Fraction as F
from itertools import product
import math
import sys
import unittest

LIMIT=F(1,20)
B=(F(4,100),F(3,100))
DISJOINT=((True,False,F(4,100)),(False,True,F(3,100)),
          (False,False,F(93,100)))
NESTED=((True,True,F(3,100)),(True,False,F(1,100)),
        (False,False,F(96,100)))
ALLOCATABLE=((True,False,F(1,100)),(False,True,F(4,100)),
             (False,False,F(95,100)))


def summarize(scenarios):
    if not scenarios or any(p<0 for _,_,p in scenarios) or sum(
            p for _,_,p in scenarios)!=1:
        raise ValueError("not a probability model")
    a=sum((p for e,_,p in scenarios if e),F(0))
    b=sum((p for _,e,p in scenarios if e),F(0))
    joint=sum((p for i,j,p in scenarios if i or j),F(0))
    return (a,b),joint


def verify_budget(marginals,allocation,limit):
    if len(marginals)!=len(allocation) or any(not 0<=b<=1 for b in allocation):
        raise ValueError("invalid allocation")
    return sum(allocation)<=limit and all(p<=b for p,b in zip(marginals,allocation))


def miss(p,n):
    return (1-p)**n


class Evidence(unittest.TestCase):
    def test_same_marginals_opposite_joint_decisions(self):
        for data,overlap,want in ((DISJOINT,F(0),F(7,100)),
                                 (NESTED,F(3,100),F(4,100))):
            m,j=summarize(data)
            self.assertEqual(m,B)
            self.assertEqual(j,want)
            self.assertEqual(j,sum(B)-overlap)
        self.assertTrue(all(x<=LIMIT for x in B))
        self.assertGreater(summarize(DISJOINT)[1],LIMIT)
        self.assertLess(summarize(NESTED)[1],LIMIT)

    def test_conservative_budget_and_reassignment(self):
        eps=(LIMIT/2,LIMIT/2)
        self.assertFalse(verify_budget(B,eps,LIMIT))
        self.assertFalse(verify_budget(B,B,LIMIT))
        m,p=summarize(ALLOCATABLE)
        self.assertFalse(verify_budget(m,eps,LIMIT))
        self.assertTrue(verify_budget(m,m,LIMIT))
        self.assertEqual(p,LIMIT)

    def test_independent_joint_and_first_surviving(self):
        a,b=B
        independent=[(i,j,(a if i else 1-a)*(b if j else 1-b))
                     for i,j in product((False,True),repeat=2)]
        self.assertEqual(summarize(independent)[1],1-(1-a)*(1-b))
        after_surviving=b/(1-a)
        self.assertEqual(a+(1-a)*after_surviving,summarize(DISJOINT)[1])
        self.assertNotEqual(after_surviving,b)

    def test_validation_sample_bound_and_selection_limitation(self):
        self.assertAlmostEqual(float(miss(F(1,20),20)),.95**20)
        self.assertGreater(miss(F(1,20),58),F(1,20))
        self.assertLess(miss(F(1,20),59),F(1,20))
        self.assertGreater(1-math.pow(.05,1/20),.05)

    def test_report_refuses_bad_probability_or_allocation(self):
        with self.assertRaises(ValueError):
            summarize(DISJOINT[:-1])
        with self.assertRaises(ValueError):
            summarize(((True,True,F(-1,10)),(False,False,F(11,10))))
        with self.assertRaises(ValueError):
            verify_budget(B,(F(1,100),),LIMIT)


if __name__=="__main__":
    if sys.argv[1:]==["--demo"]:
        for tag,data in (("disjoint",DISJOINT),("nested",NESTED),
                         ("reallocation",ALLOCATABLE)):
            m,p=summarize(data)
            print(tag,"marginals",m,"union",p,"joint pass",p<=LIMIT)
        print("20 draws, true 5% risk: no failures",float(miss(LIMIT,20)))
    else:
        unittest.main()
