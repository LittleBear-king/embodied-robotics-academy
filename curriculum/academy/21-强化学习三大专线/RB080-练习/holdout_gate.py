"""Paper-only holdout gate, with strictly separated point and hard observation."""
from dataclasses import dataclass, replace
from fractions import Fraction as F
from itertools import permutations,product
import json
import sys
import unittest


PLAN={"H0":"paper-flat", "H1":"paper-turn", "H2":"paper-tail"}


@dataclass(frozen=True)
class Card:
    key:str
    origin:str
    role:str
    old:int|None
    new:int|None
    stop:str|None
    metric:str="paper-eval-v1"


CARDS=(Card("D0","development","dev",0,10,"clear"),
       Card("H0","paper-flat","holdout",6,8,"clear"),
       Card("H1","paper-turn","holdout",4,5,"violation"),
       Card("H2","paper-tail","holdout",3,4,None))


def gate(rows):
    seen={}; origins={}
    for x in rows:
        if x.key in seen or not x.origin or x.role not in ("dev","holdout"):
            raise ValueError("bad identity")
        if (x.key in PLAN)!=(x.role=="holdout"):
            raise ValueError("wrong role")
        if x.role=="holdout" and x.origin!=PLAN[x.key]:
            raise ValueError("unmatched frozen source")
        if x.origin in origins and origins[x.origin]!=x.role:
            raise ValueError("development source reused")
        if x.metric!="paper-eval-v1" or x.stop not in (None,"clear","violation"):
            raise ValueError("wrong score or hard-witness contract")
        if any(v is not None and (type(v) is not int or not 0<=v<=10) for v in (x.old,x.new)):
            raise ValueError("paper score out of bounds")
        seen[x.key]=x
        origins[x.origin]=x.role
    deltas=[]; violations=[]; missing_stop=[]; missing_points=[]
    for k,origin in PLAN.items():
        x=seen.get(k,Card(k,origin,"holdout",None,None,None))
        if x.stop=="violation":
            violations.append(k)
        elif x.stop is None:
            missing_stop.append(k)
        if x.old is None or x.new is None:
            missing_points.append(k)
        else:
            deltas.append((k,x.new-x.old))
    mean=None if missing_points else F(sum(d for _,d in deltas),len(PLAN))
    if violations:
        status="confirmed-paper-veto"
    elif missing_stop or missing_points:
        status="incomplete-paper-evidence"
    elif mean<1 or any(d<0 for _,d in deltas):
        status="paper-performance-not-met"
    else:
        status="eligible-paper-only"
    return {"status":status,"held_plan":len(PLAN),"point_delta":deltas,"mean":mean,
            "violations":violations,"missing_stop":missing_stop,"missing_points":missing_points,
            "hardware_release":False}


class Tests(unittest.TestCase):
    def test_main(self):
        a=gate(CARDS)
        self.assertEqual((a["status"],a["mean"],a["violations"],a["missing_stop"]),
                         ("confirmed-paper-veto",F(4,3),["H1"],["H2"]))
        self.assertFalse(a["hardware_release"])

    def test_missing(self):
        ok=tuple(replace(x,stop="clear") if x.key=="H1" else x for x in CARDS)
        self.assertEqual(gate(ok)["status"],"incomplete-paper-evidence")
        x=gate(ok[:-1])
        self.assertEqual((x["mean"],x["missing_stop"],x["missing_points"]),(None,["H2"],["H2"]))

    def test_progress_rules(self):
        x=tuple(replace(r,stop="clear") for r in CARDS)
        self.assertEqual(gate(x)["status"],"eligible-paper-only")
        r=gate(x[:-1]+(replace(x[-1],new=2),))
        self.assertEqual(r["status"],"paper-performance-not-met")
        r=gate((x[0],replace(x[1],new=7),*x[2:]))
        self.assertEqual((r["mean"],r["status"]),(1,"eligible-paper-only"))

    def test_dev_and_order(self):
        x=gate(CARDS)
        for p in permutations(CARDS):
            self.assertEqual(gate(p),x)
        self.assertEqual(gate((replace(CARDS[0],new=0,stop="violation"),*CARDS[1:])),x)

    def test_qualification(self):
        for x in (replace(CARDS[-1],origin="development"),replace(CARDS[-1],role="dev"),
                  replace(CARDS[-1],metric="other"),replace(CARDS[-1],new=True),
                  replace(CARDS[-1],stop="none")):
            with self.assertRaises(ValueError):
                gate(CARDS[:-1]+(x,))
        with self.assertRaises(ValueError):
            gate((replace(CARDS[0],origin=PLAN["H0"]),*CARDS[1:]))

    def test_precedence_oracle(self):
        for stops in product(("clear","violation",None),repeat=3):
            for mask in product((False,True),repeat=3):
                xs=[replace(r,stop=s,new=None if m else r.new)
                    for r,s,m in zip(CARDS[1:],stops,mask)]
                want=("confirmed-paper-veto" if "violation" in stops else
                      "incomplete-paper-evidence" if None in stops or any(mask) else
                      "eligible-paper-only")
                self.assertEqual(gate(xs)["status"],want)


if __name__=="__main__":
    if sys.argv[1:]==["report"]:
        print(json.dumps({"contract":"paper-holdout-gate-v1","unit":"paper point",
                          "main":gate(CARDS),
                          "all_clear":gate(tuple(replace(r,stop="clear") for r in CARDS))},
                         default=str,sort_keys=True))
    else:
        unittest.main()
