from fractions import Fraction as F
from itertools import product
from pathlib import Path
import json
import unittest

from model import interval,report

DATA=json.loads(Path(__file__).with_name("cases.json").read_text())


def events(n,p):
    totals=[F(0)]*(n+1)
    for states in product((False,True),repeat=n):
        weight=F(1)
        for failed in states:
            weight*=p if failed else 1-p
        totals[sum(states)]+=weight
    return totals


class Paper(unittest.TestCase):
    def test_book(self):
        r=report(DATA)
        self.assertEqual((r["total"],r["evaluated"],r["failures"]),(8,6,3))
        self.assertEqual(r["by_reason"]["timeout"],
                         dict(count=2,among_failures=F(2,3),among_evaluated=F(1,3)))
        self.assertEqual(r["by_reason"]["unknown"]["among_failures"],F(1,3))
        no=report(dict(DATA,tasks=[["a","pending",None]]))
        self.assertIsNone(no["failure_rate"])
        self.assertIsNone(no["failure_interval"])
        zero=report(dict(DATA,tasks=[["a","success",None]]))
        self.assertEqual(zero["failure_rate"],0)
        self.assertGreater(zero["failure_interval"][1],0)
        self.assertIsNone(zero["focus_interval"])
        self.assertIsNone(report(dict(DATA,binomial_classroom_assumption=False))["failure_interval"])
        with self.assertRaises(ValueError):
            report(dict(DATA,tasks=DATA["tasks"]+DATA["tasks"][:1]))

    def test_independent_grid(self):
        checked=0
        for n,alpha,g in product(range(1,6),(F(1,5),F(1,10)),(10,16)):
            ps=[F(j,g) for j in range(g+1)]
            tab=[events(n,p) for p in ps]
            for f in range(n+1):
                lo=0 if f==0 else max(p for p,row in zip(ps,tab) if sum(row[f:])<=alpha/2)
                hi=1 if f==n else min(p for p,row in zip(ps,tab) if sum(row[:f+1])<=alpha/2)
                self.assertEqual(interval(n,f,alpha,g),(lo,hi))
                checked+=1
            for p,row in zip(ps,tab):
                coverage=sum(mass for f,mass in enumerate(row)
                             if interval(n,f,alpha,g)[0]<=p<=interval(n,f,alpha,g)[1])
                self.assertGreaterEqual(coverage,1-alpha)
        self.assertEqual(checked,80)

    def test_fixed_example(self):
        self.assertEqual(interval(2,0,F(1,5),10),(0,F(7,10)))
        self.assertEqual(interval(2,2,F(1,5),10),(F(3,10),1))
