from fractions import Fraction as F
from itertools import product
from pathlib import Path
import unittest
import json

from model import evaluate

DATA=json.loads(Path(__file__).with_name("cases.json").read_text())


def oracle(a,b,y,W,lo,hi):
    for u,v,sign in product((-a,a),(-b,b),(-1,1)):
        qa=W-sign*y+sign*v
        qb=-2*sign*u
        qc=W-sign*y-sign*v
        samples=[lo,hi]
        if qa>0:
            vertex=-F(qb)/(2*qa)
            if lo<vertex<hi:
                samples.append(vertex)
        if min(qa*t*t+qb*t+qc for t in samples)<0:
            return False
    return True


class Paper(unittest.TestCase):
    def test_named_examples(self):
        results=[evaluate(c) for c in DATA]
        self.assertEqual([(r["position"],r["angle"],r["swept"]) for r in results],
            [(True,False,True),(True,True,False),(True,True,True),
             (False,True,True),(True,True,False),(True,True,None)])
        self.assertEqual(results[1]["max_radius_sq"],"25")
        for ends in ([0,0],[1,1]):
            self.assertTrue(oracle(3,4,0,F(9,2),*ends))
        with self.assertRaises(ValueError):
            evaluate(dict(DATA[0],span=[0,F(1,5)]))

    def test_quadratics(self):
        points=tuple(F(i,4) for i in range(-4,5))
        widths=tuple(F(i,2) for i in range(16))
        n=0
        for a,b,y,W,lo,hi in product((1,2,3),(1,2,4),(-2,0,2),widths,points,points):
            if lo>hi:
                continue
            card=dict(x=0,y=y,pos=3,end=hi,aim=F(1,4),span=[lo,hi],a=a,b=b,W=W)
            self.assertIs(evaluate(card)["swept"],oracle(a,b,y,W,lo,hi))
            n+=1
        self.assertEqual(n,19440)

    def test_invariances(self):
        card=dict(DATA[1],y=F(1,2))
        r=evaluate(card)
        scaled=dict(card,**{k:F(card[k])*2 for k in ("x","y","pos","W","a","b")})
        mirror=dict(card,y=-F(card["y"]),end=-F(card["end"]),span=[-F(t) for t in card["span"][::-1]])
        self.assertEqual(evaluate(mirror),r)
        rr=evaluate(scaled)
        self.assertEqual([rr[k] for k in ("position","angle","swept")],
                         [r[k] for k in ("position","angle","swept")])
        self.assertEqual(F(rr["max_radius_sq"]),4*F(r["max_radius_sq"]))
