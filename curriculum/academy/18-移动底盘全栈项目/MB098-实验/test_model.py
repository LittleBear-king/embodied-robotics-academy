from itertools import combinations_with_replacement,product
import json
import unittest
from model import classify,fixture,report

def oracle(event,anchor,window):
    sample = {x-y for x in range(event[0],event[1]+1) for y in range(anchor[0],anchor[1]+1)}
    inside = sample & set(range(window[0],window[1]+1))
    membership = "outside" if not inside else ("certain" if inside == sample else "possible")
    signs = {(value > 0)-(value < 0) for value in sample}
    order = {-1:"before",1:"after"}.get(next(iter(signs)), "not_strict") if len(signs) == 1 else "not_strict"
    return [min(sample),max(sample)],membership,order

class Tests(unittest.TestCase):
    def test_independent_grid(self):
        intervals = tuple(combinations_with_replacement(range(-2,3),2))
        for event,anchor,window in product(intervals,repeat=3):
            self.assertEqual(classify(event,anchor,window),oracle(event,anchor,window))

    def test_hand_calculated_fixture_and_minimality(self):
        d = fixture()
        obtained = report(d)
        self.assertEqual(obtained["excluded"],{"kind_out_of_scope":1,"different_era":1,
            "incomparable_clock":1,"missing_event_time":1,"outside_window":1})
        expected = [
            ("protect",[-6,-3],"certain","before"),
            ("command",[-9,-4],"possible","before"),
            ("recovery",[0,4],"certain","not_strict"),
            ("state",[2,7],"possible","after"),
        ]
        self.assertEqual(obtained["rows"],[
            dict(zip(("alias","kind","relative","window","order"),(f"e{i}",*values)))
            for i,values in enumerate(expected,1)])
        for token in ("PRIVATE-SYNTHETIC","old-1","paper-a","paper-clock"):
            self.assertNotIn(token,json.dumps(obtained))
        d["window"][0] = -3
        self.assertEqual(report(d)["rows"][0]["window"],"possible")
        d["window"][0] = -2
        self.assertEqual(report(d)["rows"][0]["kind"],"recovery")
        d["entries"][2]["tick"][0] = 23
        self.assertEqual(report(d)["rows"][0]["order"],"after")

    def test_reject_bad_inputs(self):
        for invalid in ((1,0),(True,2),(0.2,3)):
            with self.assertRaises(ValueError):
                classify(invalid,(0,0),(-1,1))
        d = fixture()
        d["entries"].append(d["entries"][0])
        with self.assertRaises(ValueError):
            report(d)
