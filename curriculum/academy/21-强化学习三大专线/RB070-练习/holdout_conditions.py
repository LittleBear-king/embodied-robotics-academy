"""Fixed paper holdout, paired deltas and missing-score sensitivity."""
from dataclasses import dataclass,replace
from fractions import Fraction as F
from itertools import permutations,product
import json
import sys
import unittest


@dataclass(frozen=True)
class Case:
    key:str
    family:str
    split:str
    a:int|None
    b:int|None


ROWS=(Case("T0","train-origin","fit",4,3),
      Case("D0","dev-origin","select",8,3),
      Case("H0","paper-warm","holdout",2,5),
      Case("H1","paper-cool","holdout",4,3),
      Case("H2","paper-new","holdout",None,6))
PLAN=("H0","H1","H2")


def audit(rows,plan=PLAN):
    by={}; owners={}
    if not plan or len(set(plan))!=len(plan):
        raise ValueError("bad frozen plan")
    for r in rows:
        if r.key in by or not r.key or not r.family or r.split not in ("fit","select","holdout"):
            raise ValueError("bad identity or split")
        if r.family in owners and owners[r.family]!=r.split:
            raise ValueError("source family crosses split")
        if (r.key in plan)!=(r.split=="holdout"):
            raise ValueError("holdout not matching plan")
        if any(x is not None and (type(x) is not int or not 0<=x<=10) for x in (r.a,r.b)):
            raise ValueError("score outside paper reference support")
        owners[r.family]=r.split
        by[r.key]=r
    paired=[];missing=[]
    lo=hi=0
    for k in plan:
        r=by.get(k,Case(k,"unresolved","holdout",None,None))
        al,ah=(0,10) if r.a is None else (r.a,r.a)
        bl,bh=(0,10) if r.b is None else (r.b,r.b)
        lo+=bl-ah
        hi+=bh-al
        if r.a is not None and r.b is not None:
            paired.append((k,r.b-r.a))
        else:
            missing.append((k,r.a is None,r.b is None))
    n=len(plan)
    return {"planned":n,"paired":paired,"unresolved":missing,
            "paired_mean":F(sum(d for _,d in paired),len(paired)) if paired else None,
            "full_mean":F(lo,n) if not missing else None,
            "full_bound":[F(lo,n),F(hi,n)]}


class Tests(unittest.TestCase):
    def test_main(self):
        a=audit(ROWS)
        self.assertEqual(a["paired"],[("H0",3),("H1",-1)])
        self.assertEqual((a["paired_mean"],a["full_mean"],a["full_bound"]),
                         (1,None,[F(-2,3),F(8,3)]))

    def test_absent(self):
        a=audit(ROWS[:-1])
        self.assertEqual(a["unresolved"],[("H2",True,True)])
        self.assertEqual(a["full_bound"],[F(-8,3),F(4)])
        a=audit([])
        self.assertEqual((a["paired_mean"],a["full_bound"]),(None,[F(-10),F(10)]))

    def test_reject(self):
        for r in (ROWS+ROWS[:1],ROWS[:-1]+(replace(ROWS[-1],family="dev-origin"),),
                  ROWS[:-1]+(replace(ROWS[-1],key="H9"),),
                  ROWS[:-1]+(replace(ROWS[-1],a=11),),
                  ROWS[:-1]+(replace(ROWS[-1],split="select"),)):
            with self.assertRaises(ValueError):
                audit(r)
        with self.assertRaises(ValueError):
            audit([],("H0","H0"))

    def test_permutation(self):
        for rows in permutations(ROWS):
            self.assertEqual(audit(rows),audit(ROWS))

    def test_dev_not_holdout(self):
        a=audit(ROWS)
        self.assertEqual(a,audit((replace(ROWS[0],a=10),replace(ROWS[1],b=10))+ROWS[2:]))

    def test_completion_oracle(self):
        def opts(x):
            return range(11) if x is None else (x,)
        for a,b in product((None,0,2,10),repeat=2):
            rows=ROWS[:-1]+(replace(ROWS[-1],a=a,b=b),)
            v=[F(2+y-x,3) for x,y in product(opts(a),opts(b))]
            r=audit(rows)
            self.assertEqual(r["full_bound"],[min(v),max(v)])
            self.assertEqual(r["full_mean"],v[0] if a is not None and b is not None else None)


if __name__=="__main__":
    if sys.argv[1:]==["report"]:
        print(json.dumps({"contract":"paper-holdout-v1","score_unit":"paper point",
                          "comparison":"B-A","report":audit(ROWS)},default=str,sort_keys=True))
    else:
        unittest.main()
