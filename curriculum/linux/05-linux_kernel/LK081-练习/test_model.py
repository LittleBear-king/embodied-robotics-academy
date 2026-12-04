from copy import deepcopy
from itertools import product
import json
from pathlib import Path
import unittest
from model import evaluate

D=json.loads(Path(__file__).with_name("cases.json").read_text())


class TestAudit(unittest.TestCase):
    def test_hand_and_immutability(self):
        d=deepcopy(D)
        self.assertEqual(evaluate(**d),("allowed","match",["乙"],"paired-count",4,"restored"))
        self.assertEqual(d,D)

    def test_scope_identity_and_budget(self):
        for sites in ([],["乙","乙"],["乙","丙"],["丙"]):
            d=deepcopy(D);d["selection"]["sites"]=sites;d["receipt"]["enabled"]=["甲"]
            self.assertEqual(evaluate(**d)[:4],("scope","match",[],"unattributed"))
        d=deepcopy(D);d["selection"]["environment"][1]="其他"
        self.assertEqual(evaluate(**d)[0],"identity")
        d=deepcopy(D);d["approved"]=["甲","乙"];d["selection"]["sites"]=["甲","乙"]
        self.assertEqual(evaluate(**d)[0],"budget")

    def test_outside_and_rollback_are_distinct(self):
        d=deepcopy(D);d["receipt"]["enabled"]=["乙"];d["restored"]["enabled"]=[]
        self.assertEqual(evaluate(**d),("allowed","diverged",["乙","甲"],"unattributed",None,"different"))
        d["restored"]["environment"][0]="旧"
        self.assertEqual(evaluate(**d)[-1],"unverified")

    def test_empty_count_differs_from_incomplete_and_overrun(self):
        for generated,seen,complete,evidence in ((0,0,True,"paired-count"), (2,0,True,"incomplete"),
                (0,0,False,"incomplete"),(15,15,True,"overrun"),(True,True,True,"incomplete")):
            d=deepcopy(D)
            d["observation"].update(generated=generated,seen=seen,complete=complete)
            self.assertEqual(evaluate(**d)[3],evidence)
            self.assertEqual(evaluate(**d)[4],-2 if evidence=="paired-count" else None)

    def test_independent_site_bitsets(self):
        ids=("甲","乙","丙")
        bitset=lambda n:[s for i,s in enumerate(ids) if (n>>i)&1]
        checks=0
        for pre,eff,tail,allowed in product(range(8),range(8),range(8),(False,True)):
            d=deepcopy(D)
            d["baseline"]["enabled"]=bitset(pre);d["receipt"]["enabled"]=bitset(eff)
            d["restored"]["enabled"]=bitset(tail)
            if not allowed:
                d["selection"]["sites"]=[]
            expected=pre|2 if allowed else pre
            evidence="paired-count" if allowed and eff==expected and pre!=eff else "unattributed"
            self.assertEqual(evaluate(**d),("allowed" if allowed else "scope",
                "match" if eff==expected else "diverged",sorted(bitset(pre^eff)),evidence,
                4 if evidence=="paired-count" else None,"restored" if pre==tail else "different"))
            checks+=1
        self.assertEqual(checks,1024)

    def test_wrong_epoch_and_window(self):
        d=deepcopy(D);d["receipt"]["environment"][1]="错"
        self.assertEqual(evaluate(**d)[1:5],("unknown",None,"unattributed",None))
        d=deepcopy(D);d["observation"]["window"]=["负载卡",3]
        self.assertEqual(evaluate(**d)[3],"incomplete")


if __name__=="__main__":
    unittest.main()
