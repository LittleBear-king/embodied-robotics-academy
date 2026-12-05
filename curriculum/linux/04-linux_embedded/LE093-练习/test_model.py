import unittest
from fractions import Fraction
from itertools import product
from pathlib import Path
import json

from model import decide


FIELDS = ("scope","anchor","count","published_band","permits_real_action")


class PaperPlan(unittest.TestCase):
    def test_fixed(self):
        rows = json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))
        actual = [tuple(decide(r)[k] for k in FIELDS) for r in rows]
        self.assertEqual(actual, [
            ("valid","valid","valid","at-most-quarter",False),
            ("valid","valid","valid","over-quarter",False),
            ("valid","valid","no-denominator",None,False),
            ("valid","valid","invalid",None,False),
            ("valid","unknown","blocked",None,False),
            ("denied","blocked","blocked",None,False),
            ("valid","valid","missing",None,False),
        ])

    def test_fraction_oracle(self):
        states = ("valid","unknown","denied")
        for s,a in product(states, repeat=2):
            for n,k in product(range(12), repeat=2):
                row = {"scope":s,"anchor":a,"count":[n,k]}
                possibilities = {
                    (True,True):("valid","valid","invalid" if k>n else
                                 "no-denominator" if n==0 else "valid"),
                    (True,False):("valid",a,"blocked"),
                    (False,True):(s,"blocked","blocked"),
                    (False,False):(s,"blocked","blocked"),
                }
                expected = possibilities[s=="valid", a=="valid"]
                ratio = Fraction(k,n) if expected[2]=="valid" else None
                result = decide(row)
                self.assertEqual(tuple(result[j] for j in FIELDS[:3]), expected)
                self.assertEqual(result["published_band"], None if ratio is None else
                                 ("at-most-quarter","over-quarter")[ratio>Fraction(1,4)])
                self.assertIs(result["permits_real_action"],False)

    def test_minimal_projection(self):
        example = {"scope":"valid","anchor":"valid","count":[8,2]}
        clean = decide(example)
        self.assertEqual(set(clean),set(FIELDS))
        for synthetic in ("PAPER-PLACE", {"PAPER-ID":"MOCK"}, ["PLACE","MOCK"], None, 123):
            self.assertEqual(clean,decide({**example,"note":synthetic}))
        self.assertNotIn("8",json.dumps(clean))

    def test_blocking_and_shape(self):
        examples = ([8,False],[-1,0],[0.0,0],[1],[0,2],{"x":1})
        for synthetic in examples:
            self.assertEqual(decide({"scope":"denied","anchor":"valid","count":synthetic})["count"],"blocked")
            self.assertEqual(decide({"scope":"valid","anchor":"valid","count":synthetic})["count"],"invalid")
        with self.assertRaises(ValueError):
            decide({"scope":"valid","anchor":"valid","count":[1,0],"unexpected":True})
