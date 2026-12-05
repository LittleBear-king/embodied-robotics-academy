import json
from itertools import combinations_with_replacement,product
from pathlib import Path
import unittest

from model import audit

ROLE_FRAME=(("command","request"),("wheel","axis"),("model","estimate"),("ground","floor"))


class Audit(unittest.TestCase):
    def test_fixed_logs(self):
        rows=json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))
        actual=[audit(x) for x in rows]
        self.assertEqual([x["states"]["ground"] for x in actual],[
            "missing","missing","missing","positive","zero-possible","zero-possible","missing",
            "negative","mixed","missing"])
        self.assertEqual([i for i,r in enumerate(actual) if r["paper_ground_nonzero"]],[3,7])
        self.assertEqual(actual[6]["ignored"],[[0,["other-subject","other-window","wrong-frame"]]])
        self.assertEqual(actual[8]["included_bands"]["ground"],["negative","positive"])
        self.assertTrue(all(r["actual_motion"]=="not-tested" and not r["permits_real_action"] for r in actual))

    def test_finite_possible_projection_oracle(self):
        checked=0
        for (kind,want_frame),subject,window,frame,(a,b) in product(
                ROLE_FRAME,("T","U"),("W","V"),("request","axis","estimate","floor"),
                list(combinations_with_replacement(range(-3,4),2))):
            admitted=(subject,window,frame)==("T","W",want_frame)
            signs={x<0 for x in range(a,b+1)}
            zero=0 in range(a,b+1)
            band="zero-possible" if zero else "negative" if signs=={True} else "positive"
            r=audit([[kind,subject,window,frame,a,b]])
            self.assertEqual(r["states"][kind],band if admitted else "missing")
            self.assertEqual(r["paper_ground_nonzero"],admitted and kind=="ground" and not zero)
            self.assertEqual(r["actual_motion"],"not-tested")
            self.assertIs(r["permits_real_action"],False)
            checked+=1
        self.assertEqual(checked,1792)

    def test_no_transfer_and_repeat_invariance(self):
        notes=[["command","T","W","request",3,4],["wheel","T","W","axis",3,4],
               ["model","T","W","estimate",3,4]]
        self.assertEqual(audit(notes),audit(notes[::-1]*2))
        self.assertEqual(audit(notes)["states"]["ground"],"missing")
        self.assertEqual(audit(notes+[["ground","T","W","floor",0,0]])["states"]["ground"],"zero-possible")

    def test_malformed(self):
        for row in (["measured","T","W","floor",1,2],["ground","T","W","floor",2,1],
                    ["ground","T","W","floor",True,1],["ground","T","W","floor",20,21]):
            with self.subTest(row=row),self.assertRaises(ValueError):
                audit([row])
