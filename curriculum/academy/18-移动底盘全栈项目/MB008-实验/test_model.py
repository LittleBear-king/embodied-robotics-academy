from fractions import Fraction
import json
from itertools import product
from pathlib import Path
import unittest

from model import interpret


def card(l,r,regime="rolling",window="same",ref=None):
    return {"regime":regime,"wheel_window":window,"left":l,"right":r,"ground_ref":ref}


class Wheels(unittest.TestCase):
    def test_four_cases_and_refs(self):
        rows = json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))
        reports = [interpret(x) for x in rows]
        self.assertEqual([r["rim_equiv"] for r in reports[:4]],[["6","6"]]*4)
        self.assertEqual([r["wheel_model"] for r in reports[:4]],[None]*3+[{"axis_arc":"6","heading_rad":"0"}])
        self.assertEqual([r["ground_projection_given"] for r in reports],[None,2,None,None,5,None,0,0])
        self.assertEqual(reports[5]["wheel_model"],{"axis_arc":"9/2","heading_rad":"1/4"})
        self.assertEqual(reports[6]["wheel_model"],{"axis_arc":"0","heading_rad":"1/2"})
        self.assertEqual([r["model_blockers"] for r in reports[:5]],
                         [["no-contact"],["known-slip"],["condition-unknown"],[],["wheel-window-mismatch"]])

    def test_independent_inverse_grid(self):
        checked = 0
        for l,r,regime,window,ref in product(range(-2,3),range(-2,3),
                ("lifted","slip","unverified","rolling"),("same","other"),
                (None,{"window":"same","dx":0},{"window":"other","dx":1})):
            # For s=m/4 and theta=n/8, left/right constraints become m∓3n=6l,6r.
            solutions = [(m,n) for m,n in product(range(-12,13),range(-4,5))
                         if m-3*n==6*l and m+3*n==6*r]
            self.assertEqual(len(solutions),1)
            m,n = solutions[0]
            expect = {"axis_arc":str(Fraction(m,4)),"heading_rad":str(Fraction(n,8))}
            result = interpret(card(l,r,regime,window,ref))
            self.assertEqual(result["wheel_model"],expect if (regime,window)==("rolling","same") else None)
            independent = ref["dx"] if ref is not None and ref["window"]=="same" else None
            self.assertEqual(result["ground_projection_given"],independent)
            self.assertEqual(result["actual_test"],"not-run")
            self.assertIs(result["permits_real_action"],False)
            checked += 1
        self.assertEqual(checked,600)

    def test_no_projection_conflation(self):
        v = interpret(card(4,4,"rolling",ref={"window":"same","dx":2}))
        self.assertEqual(v["wheel_model"]["axis_arc"],"6")
        self.assertEqual(v["ground_projection_given"],2)
        self.assertNotIn("ground_distance",v)
        self.assertIsNone(interpret(card(0,0,"unverified"))["wheel_model"])

    def test_schema(self):
        for edits in ({"left":True},{"right":21},{"regime":"fast"},{"wheel_window":"?"},
                      {"ground_ref":{"window":"same","dx":False}}):
            with self.subTest(edits=edits),self.assertRaises(ValueError):
                interpret({**card(0,0),**edits})
