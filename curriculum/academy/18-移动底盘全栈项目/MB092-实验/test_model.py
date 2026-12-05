from fractions import Fraction as F
from itertools import combinations_with_replacement, product
from pathlib import Path
import json
import unittest
from model import evaluate,order,voltage

DATA=json.loads(Path(__file__).with_name("cases.json").read_text())


class Paper(unittest.TestCase):
    def test_identity_and_margins(self):
        r={x["id"]:evaluate(x) for x in DATA}
        keys=("both","low_zero","high_growth","high_zero")
        self.assertEqual([(r[k]["voltage"],r[k]["counter"]) for k in keys],
                         [("low","growing"),("low","zero"),("not low","growing"),("not low","zero")])
        self.assertEqual(r["touch_threshold"]["voltage"],"unknown")
        for k in ("reset","wrong_window","drop_counter"):
            self.assertIsNone(r[k]["delta"])
            self.assertEqual(r[k]["counter"],"unknown")
        self.assertEqual(r["wrong_axis"]["voltage"],"unknown")
        self.assertEqual(r["both"]["order"],"voltage before")
        self.assertEqual(r["touch_time"]["order"],"unordered")
        self.assertEqual(r["reversed"]["order"],"count before")
        self.assertIsNone(r["missing_event"]["order"])
        self.assertTrue(all(q["coupling"]=="not assessed" for q in r.values()))

    def test_order_grid(self):
        spans=list(combinations_with_replacement(range(8),2))
        n=0
        for p,c in product(spans,repeat=2):
            seen={("voltage before" if i<j else "count before" if j<i else "equal")
                  for i,j in product(range(p[0],p[1]+1),range(c[0],c[1]+1))}
            expected=next(iter(seen)) if len(seen)==1 and "equal" not in seen else "unordered"
            self.assertEqual(order(p,c),expected)
            self.assertEqual(order(tuple(x+4 for x in p),tuple(x+4 for x in c)),expected)
            n+=1
        self.assertEqual(n,1296)

    def test_threshold_grid(self):
        ranges=list(combinations_with_replacement(range(7),2))
        for (lo,hi),threshold in product(ranges,range(7)):
            seq=[n<threshold for n in range(lo,hi+1)]
            expected="low" if all(seq) else "not low" if not any(seq) else "unknown"
            self.assertEqual(voltage((F(lo,2),F(hi,2)),F(threshold,2)),expected)
        with self.assertRaises(ValueError):
            voltage((1,0),2)
