from fractions import Fraction as F
from itertools import product
from pathlib import Path
import json
import unittest

from model import crosses,compare

DATA=json.loads(Path(__file__).with_name("cases.json").read_text())


def time_interval(body,obstacles,span):
    lo,hi=map(F,span)
    for raw,obs in product(body,obstacles):
        a,b,z,w=map(F,raw)
        c,d,p,q=map(F,obs)
        if q<z or w<p:
            continue
        first=c-b
        last=d-a
        if first<=hi and last>=lo:
            return True
    return False


class Paper(unittest.TestCase):
    def test_cards(self):
        r=compare(DATA)
        self.assertEqual(r["low-gap"]["comparison"],
            dict(outer="extra hit",inner="both clear",mixed="extra hit"))
        self.assertTrue(r["gap-touch"]["reference"])
        self.assertTrue(r["gap-above"]["reference"])
        self.assertEqual(r["overhang-hit"]["comparison"],
            dict(outer="both hit",inner="missed hit",mixed="missed hit"))
        self.assertEqual(r["under-overhang"]["comparison"]["outer"],"extra hit")
        self.assertFalse(r["outside-height"]["reference"])
        self.assertTrue(r["middle-only"]["reference"])
        q=DATA["queries"][-1]
        for endpoint in q["span"]:
            self.assertFalse(crosses(DATA["body"],q["obstacles"],[endpoint]*2))

    def test_interval_oracle(self):
        boxes=[(a,a+w,z,z+1) for a,z,w in product(range(-2,3),range(3),(1,2))]
        spans=[(a,b) for a,b in product(range(-3,4),repeat=2) if a<=b]
        checked=0
        for body,obs,span in product(boxes,boxes,spans):
            self.assertIs(crosses([body],[obs],span),time_interval([body],[obs],span))
            checked+=1
        self.assertEqual(checked,25200)
        for c in DATA["queries"]:
            for shape in [DATA["body"],*DATA["proxies"].values()]:
                self.assertEqual(crosses(shape,c["obstacles"],c["span"]),
                                 time_interval(shape,c["obstacles"],c["span"]))

    def test_splits_and_validation(self):
        for q in DATA["queries"]:
            lo,hi=map(F,q["span"])
            mid=(lo+hi)/2
            body,obs=DATA["body"],q["obstacles"]
            self.assertEqual(crosses(body,obs,(lo,hi)),
                             crosses(body,obs,(lo,mid)) or crosses(body,obs,(mid,hi)))
            scale=lambda rows:[[F(x)*3 for x in row] for row in rows]
            self.assertEqual(crosses(body,obs,(lo,hi)),crosses(scale(body),scale(obs),(lo*3,hi*3)))
        with self.assertRaises(ValueError):
            crosses(DATA["body"],[(0,0,0,1)],(0,0))
        with self.assertRaises(ValueError):
            crosses(DATA["body"],[(0,1,0,1)],(1,0))
