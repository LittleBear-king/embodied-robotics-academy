"""Pure offline system-ID proposal & frozen holdout checks."""
from dataclasses import dataclass, replace
from fractions import Fraction as F
from itertools import permutations, product
import json
import sys
import unittest


@dataclass(frozen=True)
class Row:
    idx:str
    origin:str
    role:str
    u:int
    y:int|None
    radius:int=1
    endpoint:str="paper-position-v1"


OLD={F(1):1,F(3,2):2,F(2):3,F(5,2):2,F(3):1}
FIT=(Row("F0","fit-0","fit",2,4),Row("F1","fit-1","fit",2,5))
GOOD=Row("H0","holdout-0","holdout",4,9)


def calibrate(old, rows, holdout_plan=("H0",), fit_plan=("F0","F1")):
    if not old or any(g<=0 or w<=0 for g,w in old.items()):
        raise ValueError("invalid frozen prior grid")
    if (not holdout_plan or not fit_plan or len(set(holdout_plan+fit_plan))!=len(holdout_plan+fit_plan)):
        raise ValueError("invalid frozen plan")
    found={}; roles={}
    for r in rows:
        if r.idx in found or not r.origin or r.role not in ("fit","holdout"):
            raise ValueError("bad record identity")
        if r.idx not in (holdout_plan if r.role=="holdout" else fit_plan):
            raise ValueError("record role mismatches plan")
        if r.origin in roles and roles[r.origin]!=r.role:
            raise ValueError("fit and holdout share origin")
        if r.endpoint!="paper-position-v1" or r.radius<0 or r.u==0:
            raise ValueError("wrong endpoint, radius or uninformative command")
        found[r.idx]=r
        roles[r.origin]=r.role
    fit=[found.get(k) for k in fit_plan]
    complete=all(r is not None and r.y is not None for r in fit)
    candidates={g:w for g,w in sorted(old.items())
                if complete and all(abs(r.y-r.u*g)<=r.radius for r in fit)}
    total=sum(candidates.values())
    candidate={g:F(w,total) for g,w in candidates.items()}
    held=[found.get(k) for k in holdout_plan]
    witnessed=all(r is not None and r.y is not None for r in held)
    rejected=[]
    if witnessed:
        rejected=[g for g in candidate if any(abs(r.y-r.u*g)>r.radius for r in held)]
    if not complete:
        status="fit-evidence-incomplete"
    elif not candidate:
        status="fit-grid-rejected"
    elif not witnessed:
        status="holdout-evidence-incomplete"
    elif rejected:
        status="holdout-invalidates-proposal"
    else:
        status="paper-candidate-eligible"
    return {"candidate":list(candidate.items()),"rejected":rejected,"status":status,
            "center":sum(g*w for g,w in candidate.items()) if candidate else None,
            "operational_change":False}


class Tests(unittest.TestCase):
    def test_eligible(self):
        r=calibrate(OLD,FIT+(GOOD,))
        self.assertEqual(r["candidate"],[(F(2),F(3,5)),(F(5,2),F(2,5))])
        self.assertEqual((r["status"],r["center"],r["operational_change"]),
                         ("paper-candidate-eligible",F(11,5),False))

    def test_partial_holdout(self):
        a=calibrate(OLD,FIT+(replace(GOOD,y=8),))
        self.assertEqual((a["status"],a["rejected"]),
                         ("holdout-invalidates-proposal",[F(5,2)]))
        self.assertEqual(a["candidate"],calibrate(OLD,FIT+(GOOD,))["candidate"])
        b=calibrate(OLD,FIT+(replace(GOOD,y=12),))
        self.assertEqual(b["rejected"],[F(2),F(5,2)])

    def test_missing_and_empty(self):
        self.assertEqual(calibrate(OLD,(FIT[0],GOOD))["status"],"fit-evidence-incomplete")
        self.assertEqual(calibrate(OLD,FIT)["status"],"holdout-evidence-incomplete")
        self.assertEqual(calibrate(OLD,(replace(FIT[0],y=None),FIT[1],GOOD))["status"],
                         "fit-evidence-incomplete")
        self.assertEqual(calibrate(OLD,(replace(FIT[0],y=20),FIT[1],GOOD))["status"],
                         "fit-grid-rejected")

    def test_invalid(self):
        for x in (replace(GOOD,origin="fit-0"),replace(GOOD,endpoint="paper-other"),
                  replace(GOOD,u=0),replace(GOOD,radius=-1),replace(GOOD,role="fit")):
            with self.assertRaises(ValueError):
                calibrate(OLD,FIT+(x,))

    def test_order(self):
        for seq in permutations(FIT+(GOOD,)):
            self.assertEqual(calibrate(OLD,seq),calibrate(OLD,FIT+(GOOD,)))

    def test_interval_oracle(self):
        for u,y,r in product((-4,-1,1,4),range(-8,9),range(3)):
            a,b=sorted((F(y-r,u),F(y+r,u)))
            t=replace(FIT[0],u=u,y=y,radius=r)
            q=calibrate(OLD,(t,GOOD),fit_plan=("F0",))
            self.assertEqual([g for g,w in q["candidate"]],[g for g in OLD if a<=g<=b])


if __name__=="__main__":
    if sys.argv[1:]==["report"]:
        print(json.dumps({"contract":"paper-id-update-v1","gain_unit":"mm/paper command",
           "eligible":calibrate(OLD,FIT+(GOOD,)),
           "partial":calibrate(OLD,FIT+(replace(GOOD,y=8),)),
           "missing":calibrate(OLD,FIT)},default=str,sort_keys=True))
    else:
        unittest.main()
