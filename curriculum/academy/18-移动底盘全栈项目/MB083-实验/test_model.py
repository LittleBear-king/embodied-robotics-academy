from fractions import Fraction as F
from itertools import product,combinations_with_replacement
from pathlib import Path
import unittest
import json
from model import evaluate,report

DATA=json.loads(Path(__file__).with_name("cases.json").read_text())


class Paper(unittest.TestCase):
    def test_classroom(self):
        r=report(DATA)
        self.assertEqual([x["state"] for x in r],["all pass","mixed","all fail","unassessed"])
        self.assertEqual([x["margin"] for x in r],[(0,F(5,4)),(F(-3,4),F(1,4)),
                                                  (F(-5,2),F(-1,2)),None])
        self.assertEqual(r,report(dict(DATA,cards=DATA["cards"][::-1])))
        with self.assertRaises(ValueError):
            report(dict(DATA,cards=DATA["cards"]+DATA["cards"][:1]))

    def test_lattice(self):
        nonnegative=[F(i,2) for i in range(5)]
        signed=[F(i,2) for i in range(-4,5)]
        ranges=list(combinations_with_replacement(nonnegative,2))
        target=list(combinations_with_replacement(signed,2))
        n=0
        for N,M,T in product(ranges,ranges,target):
            c=[];d=[];r=[]
            for f,mu,t in product(nonnegative,nonnegative,signed):
                if f<N[0] or f>N[1] or mu<M[0] or mu>M[1] or t<T[0] or t>T[1]:
                    continue
                force=mu*f
                # Equivalent two-sided demand comparison.
                r.append((force-abs(t),-force<=t<=force))
                c.append(force)
                d.append(abs(t))
            all_ok=all(v for _,v in r)
            any_ok=any(v for _,v in r)
            expect=dict(state="all pass" if all_ok else "mixed" if any_ok else "all fail",
                        capacity=(min(c),max(c)),demand=(min(d),max(d)),
                        margin=(min(a for a,_ in r),max(a for a,_ in r)))
            self.assertEqual(evaluate(N,M,T),expect)
            n+=1
        self.assertEqual(n,10125)

    def test_units_and_edges(self):
        base=evaluate((1,2),(F(1,4),F(1,2)),(F(-1,2),1))
        mirror=evaluate((1,2),(F(1,4),F(1,2)),(-1,F(1,2)))
        large=evaluate((3,6),(F(1,4),F(1,2)),(F(-3,2),3))
        self.assertEqual(base,mirror)
        self.assertEqual(base["state"],large["state"])
        self.assertEqual(tuple(3*x for x in base["margin"]),large["margin"])
        self.assertEqual(evaluate((2,2),(F(1,2),F(1,2)),(1,2))["state"],"mixed")
        self.assertEqual(evaluate((0,0),(0,3),(0,0))["state"],"all pass")
        with self.assertRaises(ValueError):
            evaluate((-1,2),(0,1),(0,1))
