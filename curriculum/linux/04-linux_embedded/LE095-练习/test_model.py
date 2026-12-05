import json
import unittest
from itertools import permutations, product
from pathlib import Path

from model import classify

PIECES = {"A","B","C"}


class EvidenceRules(unittest.TestCase):
    def test_fixed_cases(self):
        cases = json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))
        reports = [classify(c) for c in cases]
        self.assertEqual([r["identity"] for r in reports], [
            "different-unit","same-unit","unknown","unknown","conflict","unknown","same-unit"])
        self.assertEqual(reports[0]["same_name"],True)
        self.assertEqual(reports[0]["same_port"],True)
        self.assertEqual(reports[1]["same_name"],False)
        self.assertEqual(reports[1]["same_port"],False)
        self.assertEqual(reports[3]["evidence"],["usable","stale"])
        self.assertTrue(all(r["session_continuity"] == "unproven" and r["permits_real_action"] is False for r in reports))

    def test_possible_world_oracle(self):
        records = [(token,q,era) for token,q,era in product((None,"A","B","C"),
                   ("verified","weak","collision"),("before","after"))
                   if token is not None or q == "weak"]
        checked = 0
        for left,right in product(records,repeat=2):
            options = []
            witness_labels = []
            for (token,q,era),target in zip((left,right),("before","after")):
                possible, label = {
                    (target,"verified"):({token},"usable"),
                    (target,"weak"):(PIECES,"insufficient"),
                    (target,"collision"):(set(),"collision"),
                }.get((era,q),(PIECES,"stale"))
                options.append(possible)
                witness_labels.append(label)
            values = {a==b for a,b in product(*options)}
            expected = {frozenset():"conflict", frozenset({True}):"same-unit",
                        frozenset({False}):"different-unit", frozenset({True,False}):"unknown"}
            for n,p in product(("N0","N1"),("left","right")):
                out = classify([["N0","left",*left],[n,p,*right]])
                self.assertEqual(out["identity"],expected[frozenset(values)])
                self.assertEqual(out["evidence"],witness_labels)
                self.assertEqual((out["same_name"],out["same_port"]),(n=="N0",p=="left"))
                self.assertEqual(out["session_continuity"],"unproven")
                self.assertIs(out["permits_real_action"],False)
                checked += 1
        self.assertEqual(checked,1600)

    def test_enumeration_permutations(self):
        checked = 0
        for ordering_old, ordering_new, place_old, place_new in product(
                list(permutations(("A","B"))),repeat=4):
            for before,after in product(("A","B"),repeat=2):
                def row(order,place,token,era):
                    return ["N"+str(order.index(token)),("left","right")[place.index(token)],
                            token,"verified",era]
                result = classify([row(ordering_old,place_old,before,"before"),
                                   row(ordering_new,place_new,after,"after")])
                self.assertEqual(result["identity"] == "same-unit",before==after)
                checked += 1
        self.assertEqual(checked,64)

    def test_bad_cards(self):
        left = ["N0","left","A","verified","before"]
        for row in (["N2","right","A","verified","after"],["N0","right",None,"verified","after"],
                    ["N0","right","B","visible","after"],["N0","right","B","verified"]):
            with self.subTest(row=row), self.assertRaises(ValueError):
                classify([left,row])
