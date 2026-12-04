from copy import deepcopy
from itertools import combinations_with_replacement,product
import json
from pathlib import Path
import unittest
from model import matrix,read

D=json.loads(Path(__file__).with_name("cases.json").read_text())


class BootMatrix(unittest.TestCase):
    def test_default_and_no_mutation(self):
        d=deepcopy(D)
        verdict,rows=matrix(**d)
        self.assertEqual(verdict,"blocked")
        self.assertEqual([r[-1] for r in rows.values()],
                         ["regression","candidate-unproved","preserved"])
        self.assertEqual(d,D)

    def test_no_run_wrong_identity_contract(self):
        d=deepcopy(D);d["baseline"].pop(0)
        self.assertEqual(matrix(**d)[1]["甲档正常"][0][0],"no-run")
        self.assertEqual(matrix(**d)[1]["甲档正常"][2],"baseline-unproved")
        d=deepcopy(D);d["candidate"][0]["clock"]="钟乙"
        self.assertEqual(matrix(**d)[1]["甲档正常"][1][0],"contract")
        d["candidate"][0]["build"]="旧纸"
        self.assertEqual(matrix(**d)[1]["甲档正常"][1][0],"identity")
        d["candidate"].append(d["candidate"][0])
        self.assertEqual(matrix(**d),("candidate-scope",None))

    def test_missing_or_order_is_not_a_failure_proof(self):
        d=deepcopy(D);d["candidate"][0]["events"].pop(1)
        self.assertEqual(matrix(**d)[1]["甲档正常"][1][0],"order")
        d=deepcopy(D);d["candidate"][0]["events"].pop()
        self.assertEqual(matrix(**d)[1]["甲档正常"][1][0],"missing")
        d["candidate"][0]["coverage"]=False
        self.assertEqual(matrix(**d)[1]["甲档正常"][1][0],"coverage")

    def test_negative_control_is_not_no_run(self):
        d=deepcopy(D);d["candidate"][-1]["events"][-1][1]="yes"
        self.assertEqual(matrix(**d)[1]["甲档拒绝控"][1][0],"wrong-end")
        d=deepcopy(D);d["candidate"][-1]["events"].pop()
        self.assertEqual(matrix(**d)[1]["甲档拒绝控"][1][0],"missing")

    def test_independent_order_and_deadline_worlds(self):
        spans=list(combinations_with_replacement(range(1,9),2))
        counts=0
        for (a,b),(c,d),stop in product(spans,spans,("root","service")):
            lane=dict(D["lanes"][0],stop=stop,limit=5)
            card=deepcopy(D["candidate"][0])
            if stop=="service":
                card["events"]=[["loader","yes",0,0],["kernel","yes",0,0],
                                ["root","yes",a,b],["service","yes",c,d]]
            else:
                card["events"]=[["loader","yes",0,0],["kernel","yes",a,b],["root","reject",c,d]]
            worlds=[(x<=y,y<=5) for x in range(a,b+1) for y in range(c,d+1)]
            if not all(order for order,_ in worlds):
                expected=("order",None)
            else:
                values={timely for _,timely in worlds}
                expected=("on-time" if values=={True} else "late" if values=={False}
                          else "deadline-unknown",(c,d))
            self.assertEqual(read(card,lane,"新纸"),expected)
            counts+=1
        self.assertEqual(counts,2592)

    def test_bad_event(self):
        d=deepcopy(D);d["candidate"][0]["events"][1][2]=True
        with self.assertRaises(ValueError):
            matrix(**d)


if __name__=="__main__":
    unittest.main()
