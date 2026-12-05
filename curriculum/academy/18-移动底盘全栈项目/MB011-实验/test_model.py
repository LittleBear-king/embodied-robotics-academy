from fractions import Fraction
from itertools import combinations_with_replacement,product
import json
from pathlib import Path
import unittest

from model import explain


def card(a=None,b=None,d=None,frame="body"):
    return dict(frame=frame,front=a,rear=b,left=b,right=a,diameter=d)


def oracle(frame,interval_a,interval_b):
    if frame is None:
        return {"status":"frame-unknown","range_mm":None}
    if interval_a is None or interval_b is None:
        return {"status":"missing","range_mm":None}
    choices={x-y for x,y in product(range(interval_a[0],interval_a[1]+1),
                                    range(interval_b[0],interval_b[1]+1))}
    flags={x>0 for x in choices}
    band={frozenset({True}):"positive",frozenset({False}):"nonpositive",
          frozenset({True,False}):"overlaps-zero"}[frozenset(flags)]
    return {"status":band,"range_mm":[str(min(choices)),str(max(choices))]}


class Geometry(unittest.TestCase):
    def test_fixed(self):
        rows=json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))
        rr=[explain(row) for row in rows]
        self.assertEqual([x["wheelbase_x"]["status"] for x in rr],
           ["positive","missing","positive","overlaps-zero","frame-unknown","positive","nonpositive"])
        self.assertEqual(rr[0]["wheelbase_x"]["range_mm"],["108","112"])
        self.assertEqual(rr[0]["wheel_track_y"]["range_mm"],["198","202"])
        self.assertEqual(rr[0]["nominal_radius"]["range_mm"],["99/2","101/2"])
        self.assertEqual(rr[2]["wheel_track_y"],{"status":"nonpositive","range_mm":["-202","-198"]})
        self.assertEqual(rr[5]["nominal_radius"]["status"],"overlaps-zero")

    def test_independent_finite_endpoint_differences(self):
        xs=[None]+[list(p) for p in combinations_with_replacement(range(-2,3),2)]
        checked=0
        for a,b,frame,d in product(xs,xs,(None,"body"),(None,[0,1],[99,101])):
            r=explain(card(a,b,d,frame))
            self.assertEqual(r["wheelbase_x"],oracle(frame,a,b))
            self.assertEqual(r["wheel_track_y"],oracle(frame,b,a))
            if d is not None:
                lows,highs = map(Fraction,r["nominal_radius"]["range_mm"])
                self.assertEqual((2*lows,2*highs),tuple(d))
            self.assertEqual(r["effective_radius"],"not-established")
            self.assertEqual(r["physical_measurement"],"not-run")
            self.assertIs(r["permits_real_action"],False)
            checked+=1
        self.assertEqual(checked,1536)

    def test_common_translation(self):
        before=explain(card([2,3],[-1,0],[2,4]))
        after=explain(card([12,13],[9,10],[2,4]))
        self.assertEqual(before,after)

    def test_schema(self):
        for field,val in (("front",[-501,0]),("rear",[0,False]),("diameter",[3,1]),("frame","map")):
            with self.subTest(field=field),self.assertRaises(ValueError):
                explain({**card(),field:val})
