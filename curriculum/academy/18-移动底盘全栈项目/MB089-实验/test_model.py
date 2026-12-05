from itertools import permutations,product
from pathlib import Path
import json
import unittest
from model import play

CASES=json.loads(Path(__file__).with_name("cases.json").read_text())
OK=CASES["approved"]


class Paper(unittest.TestCase):
    def test_scenarios(self):
        outcomes=[play(OK,x["events"]) for x in CASES["scenarios"]]
        self.assertEqual([x["recovery"] for x in outcomes],
                         ["restorable A","restorable A","restorable A","needs review","confirmed B"])
        self.assertEqual([x["confirmed"] for x in outcomes],["A","A","A","A","B"])

    def test_all_cut_points(self):
        count=0
        for order,correct,early,health,match_good,match_confirm,old_lost in product(
            permutations(OK["B"]),*( (False,True) for _ in range(6) )
        ):
            writes=[["put",k,OK["B"][k] if correct or k!="data" else OK["A"]["data"]] for k in order]
            seal=(3 if early else 4)
            events=writes[:seal]+[["seal"]]+writes[seal:]
            events+= [["trial","T"],["health","T" if match_good else "Z",health],
                      ["confirm","T" if match_confirm else "Z"]]
            finish=len(events)
            if old_lost:
                events.append(["paper_missing_old","data"])
            chain_valid=correct and not early and health and match_good and match_confirm
            for k in range(len(events)+1):
                confirmed=chain_valid and k>=finish
                tainted=old_lost and k>finish and not confirmed
                expected="confirmed B" if confirmed else "needs review" if tainted else "restorable A"
                r=play(OK,events[:k]+[["cut"]])
                self.assertEqual(r["recovery"],expected)
                self.assertEqual(r["confirmed"],"B" if confirmed else "A")
                count+=1
        self.assertEqual(count,14592)

    def test_evidence_and_reseal(self):
        rows=[["put",k,v] for k,v in OK["B"].items()]
        r=play(OK,rows+[["seal"],["put","data","s2"],["trial","T"],
                        ["health","T",True],["confirm","T"],["cut"]])
        self.assertEqual(r["recovery"],"restorable A")
        self.assertEqual(r["history"][-4]["reason"],"trial refused")
        r=play(OK,rows+[["seal"],["trial","T"],["health","T",True],["health","T",False],
                        ["confirm","T"],["cut"]])
        self.assertEqual(r["recovery"],"restorable A")
