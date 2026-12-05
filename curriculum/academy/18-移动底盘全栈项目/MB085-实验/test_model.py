from fractions import Fraction as F
from itertools import product
from pathlib import Path
import json
import unittest

from model import reference,report

DATA=json.loads(Path(__file__).with_name("cases.json").read_text())


def inverse_check(spec,phase,p,e):
    l,r=map(F,spec["wheels"])
    velocity=(l+r)/2
    omega=(r-l)/(2*spec["h"])
    R=velocity/omega
    x,y=spec["start"]
    a,b=spec["forward"]
    c,s=phase
    normal_center=(p[0]-R*e[1],p[1]+R*e[0])
    return (normal_center==(x-R*b,y+R*a) and a*e[0]+b*e[1]==c
            and a*e[1]-b*e[0]==s)


class Paper(unittest.TestCase):
    def test_cards(self):
        r=report(DATA)
        self.assertEqual(r["both"]["status"],{"A-ref":"match","B-ref":"match","A-B":"match"})
        self.assertEqual(r["shared-radius"]["status"],{"A-ref":"mismatch","B-ref":"mismatch","A-B":"match"})
        self.assertEqual(r["heading"]["per_phase"]["b"]["A-ref"],[True,False])
        self.assertEqual(r["missing"]["status"]["A-B"],"incomplete")
        self.assertIsNone(r["scope"]["per_phase"]["a"]["A-ref"])
        with self.assertRaises(ValueError):
            reference(dict(DATA,wheels=(1,1)))

    def test_inverse_witnesses(self):
        checked=0
        for e,p,h,order,k in product(((1,0),(0,1),(-1,0),(0,-1)),
                ((0,0),(3,2),(-1,4),(2,-3)),(F(1,2),1,3),((1,3),(3,1)),(1,2)):
            sign=1 if order[1]>order[0] else -1
            pairs=((1,0),(F(4,5),F(3*sign,5)),(0,sign))
            card=dict(h=h,wheels=tuple(k*x for x in order),start=p,forward=e,
                      phases=[(str(i),*v) for i,v in enumerate(pairs)])
            for i,(P,E) in reference(card).items():
                phase=pairs[int(i)]
                self.assertTrue(inverse_check(card,phase,P,E))
                self.assertFalse(inverse_check(card,phase,(P[0]+F(1,4),P[1]),E))
                self.assertFalse(inverse_check(card,phase,P,(-E[1],E[0])))
                self.assertFalse(inverse_check(card,pairs[(int(i)+1)%3],P,E))
                checked+=4
        self.assertEqual(checked,2304)

    def test_translate_and_scale(self):
        r=reference(DATA)
        k=3
        p=DATA["start"]
        s=reference(dict(DATA,h=k*DATA["h"],wheels=[k*x for x in DATA["wheels"]],
                         start=[k*p[0]+4,k*p[1]-2]))
        for key,(P,E) in r.items():
            self.assertEqual(s[key],((k*P[0]+4,k*P[1]-2),E))
