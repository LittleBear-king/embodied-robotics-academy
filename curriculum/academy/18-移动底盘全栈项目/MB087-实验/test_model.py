from itertools import product
from pathlib import Path
import copy
import json
import unittest

from model import analyze

DATA=json.loads(Path(__file__).with_name("cases.json").read_text())


def bill(card,selection,target):
    tables=[card["base"]]
    for g in card["groups"]:
        tables.append(next(r["refs"] for r in g["options"] if r["id"]==selection[g["name"]]))
    total=0
    for name,cost in card["alloc"].items():
        if not any(name in q[target] for q in tables):
            continue
        if cost is None:
            return None
        total+=cost
    return total


class Paper(unittest.TestCase):
    def test_main(self):
        r=analyze(DATA)
        self.assertEqual(r["limit"],1536)
        self.assertEqual(r["rows"][0]["phases"],dict(steady=1410,peak=1840))
        self.assertEqual(r["rows"][0]["state"],"over")
        self.assertEqual(r["chosen"],dict(choice=dict(vision="high",record="low"),
                                         state="feasible",phases=dict(steady=1180,peak=1490)))
        u=copy.deepcopy(DATA)
        u["alloc"]["VP"]=None
        self.assertTrue(analyze(u)["unknown_higher"])
        self.assertEqual(analyze(u)["chosen"]["choice"]["vision"],"low")
        u["alloc"]["K"]=None
        self.assertIsNone(analyze(u)["chosen"])

    def test_independent_cost(self):
        n=0
        for budget,high,c,peak,copy_block in product(range(5,26,4),(0,3,7),(1,4),(None,0,8),(False,True)):
            card=copy.deepcopy(DATA)
            card["budget"]=budget
            card["reserve"]=2
            card["alloc"].update(K=1,C=c,VH=high,VP=peak,VL=2,VLP=1,RH=5,RHP=2,RL=3)
            if copy_block:
                card["alloc"]["C2"]=c
                card["groups"][1]["options"][0]["refs"]["peak"].append("C2")
            out=analyze(card)
            feasible=[]
            for row in out["rows"]:
                phases={p:bill(card,row["choice"],p) for p in card["base"]}
                self.assertEqual(row["phases"],phases)
                expect="over" if any(z is not None and z>budget-2 for z in phases.values()) else (
                    "unassessed" if None in phases.values() else "feasible")
                self.assertEqual(row["state"],expect)
                if expect=="feasible":
                    feasible.append(row)
                n+=1
            self.assertEqual(out["chosen"],next(iter(feasible),None))
        self.assertEqual(n,1296)

    def test_requires_and_same_reference(self):
        card=copy.deepcopy(DATA)
        opt=card["groups"][1]["options"][0]
        opt["requires"]={"vision":["high"]}
        r=analyze(card)
        self.assertEqual(r["rows"][3]["state"],"incompatible")
        opt["refs"]["steady"].extend(["C","C"])
        self.assertEqual(r,analyze(card))
