from fractions import Fraction as F
from itertools import combinations,product
from pathlib import Path
from copy import deepcopy
import json
import unittest
from model import evaluate

DATA=json.loads(Path(__file__).with_name("cases.json").read_text())


def pairwise(values):
    return sum((F(a)-F(b))**2 for a,b in combinations(values,2))/len(values)


def oracle(groups):
    flat=[v for group in groups for unit in group for v in unit]
    block=sum(pairwise([v for unit in group for v in unit]) for group in groups)
    same=sum(pairwise(unit) for group in groups for unit in group)
    total=pairwise(flat)
    return dict(total=total,batch=total-block,unit=block-same,repeat=same)


class Paper(unittest.TestCase):
    def test_classroom(self):
        out=evaluate(DATA)
        self.assertEqual(out["ss"],dict(total=48,batch=32,unit=8,repeat=8))
        r=out["holdouts"]
        self.assertEqual([k for k in r if r[k]["global"]["passed"]],["A4","B4"])
        self.assertEqual([k for k in r if r[k]["batch"]["passed"]],["A3","B3"])
        self.assertTrue(all(row["individual"]["passed"] for row in r.values()))
        data=deepcopy(DATA)
        data["holdout"][0]["batch"]="new"
        data["holdout"][0]["enroll"]=[]
        r=evaluate(data)["holdouts"]["A3"]
        self.assertIsNone(r["batch"])
        self.assertIsNone(r["individual"])

    def test_independent_pairs(self):
        n=0
        for levels,scale in product(product((0,1),repeat=8),(F(1,2),1,3)):
            rows=[]
            for i in range(4):
                rows.append(dict(unit=str(i),batch=str(i//2),
                                 reads=[(f"{i}-{j}",levels[2*i+j]*scale) for j in range(2)]))
            card=dict(DATA,training=rows,holdout=[])
            values=[[v for _,v in r["reads"]] for r in rows]
            self.assertEqual(evaluate(card)["ss"],oracle((values[:2],values[2:])))
            n+=1
        self.assertEqual(n,768)

    def test_role_and_identity(self):
        case=deepcopy(DATA)
        case["holdout"][0]["unit"]="A1"
        with self.assertRaises(ValueError):
            evaluate(case)
        case=deepcopy(DATA)
        case["holdout"][0]["eval"][0][0]=case["holdout"][0]["enroll"][0][0]
        with self.assertRaises(ValueError):
            evaluate(case)
        case=deepcopy(DATA)
        case["training"][0]["reads"].pop()
        with self.assertRaises(ValueError):
            evaluate(case)
