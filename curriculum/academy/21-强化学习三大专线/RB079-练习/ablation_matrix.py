"""Exact offline ablation matrix over hand-written paper scores."""
from dataclasses import dataclass,replace
from fractions import Fraction as F
from itertools import product, permutations
import json
import sys
import unittest


CELLS=("00","10","01","11")
PLAN={"easy":"paper-easy-v1", "hard":"paper-hard-v1"}
COEFS={"A_given_B0":(-1,1,0,0),"A_given_B1":(0,0,-1,1),
       "B_given_A0":(-1,0,1,0),"B_given_A1":(0,-1,0,1),
       "interaction":(1,-1,-1,1),"both_vs_none":(-1,0,0,1)}


@dataclass(frozen=True)
class Row:
    block:str
    variant:str
    witness:str
    score:int|None
    budget:int=64
    metric:str="paper-point-v1"


ROWS=tuple(Row(k,c,PLAN[k],x) for k,values in
           (("easy",(7,8,6,8)),("hard",(2,2,4,7)))
           for c,x in zip(CELLS,values))


def inspect(rows):
    data={}
    for x in rows:
        key=x.block,x.variant
        if key in data or x.block not in PLAN or x.variant not in CELLS:
            raise ValueError("duplicate or unplanned cell")
        if x.witness!=PLAN[x.block] or x.budget!=64 or x.metric!="paper-point-v1":
            raise ValueError("incomparable witness, budget or metric")
        if x.score is not None and (type(x.score) is not int or not 0<=x.score<=10):
            raise ValueError("score outside paper support")
        data[key]=x.score
    results={}
    missing=[(k,c) for k in PLAN for c in CELLS if data.get((k,c)) is None]
    for name,coeff in COEFS.items():
        per={}
        for block in PLAN:
            lo=hi=0
            complete=True
            for c,k in zip(CELLS,coeff):
                if not k:
                    continue
                v=data.get((block,c))
                if v is None:
                    complete=False
                    lo+=min(0,10*k)
                    hi+=max(0,10*k)
                else:
                    lo+=k*v
                    hi+=k*v
            per[block]={"point":lo if complete else None,"bound":[lo,hi]}
        n=len(PLAN)
        bound=[F(sum(row["bound"][j] for row in per.values()),n) for j in (0,1)]
        results[name]={"by_block":per,"bound":bound,
                       "full":bound[0] if all(v["point"] is not None for v in per.values()) else None}
    return {"missing":missing,"contrasts":results}


class Tests(unittest.TestCase):
    def test_main(self):
        a=inspect(ROWS)["contrasts"]
        self.assertEqual([a[k]["full"] for k in COEFS],
                         [F(1,2),F(5,2),F(1,2),F(5,2),2,3])
        self.assertEqual([x["point"] for x in a["interaction"]["by_block"].values()],[1,3])

    def test_missing(self):
        x=inspect(ROWS[:-1])
        self.assertEqual(x["missing"],[("hard","11")])
        a=x["contrasts"]
        self.assertEqual((a["interaction"]["full"],a["interaction"]["bound"]),(None,[F(-3,2),F(7,2)]))
        self.assertEqual(a["A_given_B0"]["full"],F(1,2))

    def test_identity(self):
        for bad in (ROWS+ROWS[:1],ROWS[:-1]+(replace(ROWS[-1],witness=PLAN["easy"]),),
                    ROWS[:-1]+(replace(ROWS[-1],budget=128),),
                    ROWS[:-1]+(replace(ROWS[-1],metric="other"),),
                    ROWS[:-1]+(replace(ROWS[-1],score=11),)):
            with self.assertRaises(ValueError):
                inspect(bad)

    def test_order(self):
        for first in permutations(ROWS[:4]):
            self.assertEqual(inspect(first+ROWS[4:]),inspect(ROWS))

    def test_completion_oracle(self):
        for ia,ib in product(range(11),repeat=2):
            raw=(replace(ROWS[0],score=ia),*ROWS[1:7],replace(ROWS[-1],score=None))
            a=inspect(raw)["contrasts"]
            # Independent symbolic interaction: easy ia-6 + hard unknown-4.
            vals=[F((ia-6)+(v-4),2) for v in range(11)]
            self.assertEqual(a["interaction"]["bound"],[min(vals),max(vals)])
            self.assertEqual(inspect(raw[:-1]+(replace(raw[-1],score=ib),))
                             ["contrasts"]["interaction"]["full"],vals[ib])

    def test_zero_is_observed(self):
        r=inspect(ROWS[:-1]+(replace(ROWS[-1],score=0),))
        self.assertEqual(r["missing"],[])
        self.assertEqual(r["contrasts"]["interaction"]["full"],F(-3,2))


if __name__=="__main__":
    if sys.argv[1:]==["report"]:
        print(json.dumps({"contract":"paper-ablation-v1","score_unit":"paper point",
                          "complete":inspect(ROWS),"missing":inspect(ROWS[:-1])},
                         default=str,sort_keys=True))
    else:
        unittest.main()
