"""Pure finite paper example: no learning, no simulator, no robot."""
from collections import defaultdict
from dataclasses import dataclass
from fractions import Fraction as F
from itertools import product
import json
import sys
import unittest


LR=("L","R")


@dataclass(frozen=True)
class Witness:
    token:str
    episode:str
    available:int
    source:str="past-observation"


def accepted(w, episode, decision):
    if w is None or w.episode!=episode or w.available>decision:
        return None
    if w.source!="past-observation" or w.token not in LR:
        return None
    return w.token


def cases(left, reliability):
    left,reliability=F(left),F(reliability)
    if not 0<=left<=1 or not 0<=reliability<=1:
        raise ValueError("invalid paper probability")
    return [(s,c,(left if s=="L" else 1-left)*(reliability if s==c else 1-reliability))
            for s,c in product(LR,repeat=2)]


def solve(rows, mode):
    if mode not in ("teacher","current","history"):
        raise ValueError("bad interface")
    group=defaultdict(lambda:defaultdict(F))
    for s,c,w in rows:
        if not w:
            continue
        key=s if mode=="teacher" else c if mode=="history" else "same"
        group[key][s]+=w
    choice={key:max(LR,key=lambda action:mass[action]) for key,mass in sorted(group.items())}
    return {"choice":choice,"success":sum((group[k][v] for k,v in choice.items()),F(0))}


class Tests(unittest.TestCase):
    def test_upper_bounds(self):
        r=cases(F(2,3),F(3,4))
        self.assertEqual([solve(r,m)["success"] for m in ("teacher","current","history")],
                         [1,F(2,3),F(3,4)])
        self.assertEqual(solve(r,"history")["choice"],{"L":"L","R":"R"})

    def test_uninformative(self):
        r=cases(F(2,3),F(1,2))
        self.assertEqual(solve(r,"history")["success"],F(2,3))
        self.assertEqual(solve(cases(F(2,3),F(1,4)),"history")["choice"],{"L":"R","R":"L"})

    def test_availability(self):
        self.assertEqual(accepted(Witness("R","a",4),"a",4),"R")
        for w in (None,Witness("R","a",5),Witness("R","b",4),
                  Witness("R","a",4,"teacher-only"),Witness("X","a",4)):
            self.assertIsNone(accepted(w,"a",4))

    def test_invalid(self):
        for p,q in ((F(-1,2),0),(1,F(3,2))):
            with self.assertRaises(ValueError):
                cases(p,q)
        with self.assertRaises(ValueError):
            solve(cases(0,0),"leak")

    def test_bruteforce_oracle(self):
        for i,j in product(range(11),repeat=2):
            rows=cases(F(i,10),F(j,10))
            values=[sum(w for s,c,w in rows if s==dict(zip(LR,out))[c])
                    for out in product(LR,repeat=2)]
            self.assertEqual(solve(rows,"history")["success"],max(values))

    def test_shift(self):
        old=solve(cases(F(2,3),F(3,4)),"history")["choice"]
        new=cases(F(2,3),F(1,4))
        self.assertEqual(sum(w for s,c,w in new if old[c]==s),F(1,4))
        self.assertEqual(solve(new,"history")["success"],F(3,4))


if __name__=="__main__":
    if sys.argv[1:]==["report"]:
        r=cases(F(2,3),F(3,4))
        print(json.dumps({"contract":"paper-teacher-student-v1","unit":"categorical token",
                          "scores":{m:solve(r,m) for m in ("teacher","current","history")}},
                         default=str,sort_keys=True))
    else:
        unittest.main()
