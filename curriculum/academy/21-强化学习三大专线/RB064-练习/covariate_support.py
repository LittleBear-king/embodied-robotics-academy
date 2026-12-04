"""Synthetic paired covariate support audit. Does not train, simulate or use devices."""
from dataclasses import dataclass, replace
from fractions import Fraction as Q
from itertools import product
import json
import sys
import unittest

VERSION="paper-covariate-overlap-v1"
DOMAINS=("model","entity_proxy")
CELLS=(("flat","slow"),("flat","fast"),("slope","slow"),("slope","fast"))
LIMIT=40
PLAN={
 "M0":("model",CELLS[0]),"M1":("model",CELLS[0]),
 "M2":("model",CELLS[3]),"M3":("model",CELLS[3]),
 "P0":("entity_proxy",CELLS[0]),"P1":("entity_proxy",CELLS[1]),
 "P2":("entity_proxy",CELLS[2]),"P3":("entity_proxy",CELLS[3]),
}

@dataclass(frozen=True)
class Receipt:
    run: str
    domain: str
    terrain: str
    initial_band: str
    error_mm: int | None
    scope: str="paper-forward-error-v1"
    window: str="paper-training-independent-hold-v1"
    source: str="synthetic"
    version: str=VERSION

def receipt(k,value):
    domain,(a,b)=PLAN[k]
    return Receipt(k,domain,a,b,value)

def mean_bounds(values,n):
    if not n:
        return Q(0),Q(LIMIT)
    return Q(sum(values),n),Q(sum(values)+(n-len(values))*LIMIT,n)

def audit(rows):
    known={}
    for r in rows:
        if r.run not in PLAN or r.run in known:
            raise ValueError("run-id")
        domain,(a,b)=PLAN[r.run]
        if (r.domain,r.terrain,r.initial_band,r.scope,r.window,r.source,r.version)!=(
                domain,a,b,"paper-forward-error-v1","paper-training-independent-hold-v1",
                "synthetic",VERSION):
            raise ValueError("context")
        if r.error_mm is not None and (type(r.error_mm) is not int or not 0<=r.error_mm<=LIMIT):
            raise ValueError("error-range")
        known[r.run]=r.error_mm
    cells={}
    compared=[]
    all_low=Q(0)
    all_high=Q(0)
    marginals={}
    for d in DOMAINS:
        planned=[cell for arm,cell in PLAN.values() if arm==d]
        marginals[d]={"terrain":{a:sum(x==a for x,y in planned) for a in ("flat","slope")},
                      "initial_band":{b:sum(y==b for x,y in planned) for b in ("slow","fast")}}
    for a,b in CELLS:
        r=[]
        for d in DOMAINS:
            keys=[k for k,v in PLAN.items() if v==(d,(a,b))]
            x=[known[k] for k in keys if known.get(k) is not None]
            lo,hi=mean_bounds(x,len(keys))
            complete=bool(keys) and len(keys)==len(x)
            r.append(dict(planned=len(keys),observed=len(x),lo=lo,hi=hi,complete=complete))
        m,p=r
        lo,hi=p["lo"]-m["hi"],p["hi"]-m["lo"]
        all_low+=lo
        all_high+=hi
        paired=m["complete"] and p["complete"]
        if paired:
            compared.append(lo)
        cells[a+"/"+b]=dict(model=[m["observed"],m["planned"]],
                            entity_proxy=[p["observed"],p["planned"]],
                            signed_mm=str(lo) if paired else None,
                            status="complete_pair" if paired else
                                   "no_joint_support" if not m["planned"] or not p["planned"]
                                   else "missing_receipts",
                            conditional_sensitivity_mm=[str(lo),str(hi)])
    return dict(contract=VERSION,physical_measured=False,marginal_plan=marginals,cells=cells,
                paired_target_mass=str(Q(len(compared),4)),
                equal_over_overlap_signed_mm=str(sum(compared)/len(compared)) if compared else None,
                equal_over_all_point_mm=str(sum(compared)/4) if len(compared)==4 else None,
                equal_over_all_sensitivity_mm=[str(all_low/4),str(all_high/4)])

BASE=tuple(receipt(k,x) for k,x in zip(PLAN,(8,12,28,32,11,15,21,23)))

class Verify(unittest.TestCase):
    def test_fixed(self):
        d=audit(BASE)
        self.assertEqual(d["marginal_plan"]["model"],d["marginal_plan"]["entity_proxy"])
        self.assertEqual(d["paired_target_mass"],"1/2")
        self.assertEqual(d["equal_over_overlap_signed_mm"],"-3")
        self.assertIsNone(d["equal_over_all_point_mm"])
        self.assertEqual(d["equal_over_all_sensitivity_mm"],["-25/2","15/2"])

    def test_bounded_mean_independent(self):
        k=0
        for x,y,z in product((None,0,17,40),repeat=3):
            entries=(x,y,z)
            keys=[range(LIMIT+1) if a is None else (a,) for a in entries]
            all_sums=[sum(a) for a in product(*keys)]
            ans=(Q(min(all_sums),3),Q(max(all_sums),3))
            self.assertEqual(mean_bounds([a for a in entries if a is not None],3),ans)
            k+=1
        self.assertEqual(k,64)

    def test_unobserved_and_unsupported_different(self):
        out=audit(BASE[1:])
        self.assertEqual(out["cells"]["flat/slow"]["status"],"missing_receipts")
        self.assertEqual(out["cells"]["flat/fast"]["status"],"no_joint_support")
        self.assertEqual(out["paired_target_mass"],"1/4")

    def test_plans_cannot_be_relabelled(self):
        for j in ({"initial_band":"fast"},{"terrain":"slope"},{"domain":"entity_proxy"},
                  {"scope":"angle-error"},{"window":"startup"},{"source":"real"},
                  {"version":"v2"},{"run":"unplanned"}):
            with self.assertRaises(ValueError):
                audit((replace(BASE[0],**j),)+BASE[1:])

    def test_outcomes_are_bounded_and_unique(self):
        for a in (True,-1,41):
            with self.assertRaises(ValueError):
                audit((replace(BASE[0],error_mm=a),)+BASE[1:])
        with self.assertRaises(ValueError):
            audit(BASE+(BASE[0],))

    def test_order_and_empty(self):
        self.assertEqual(audit(BASE),audit(BASE[::-1]))
        d=audit(())
        self.assertEqual(d["paired_target_mass"],"0")
        self.assertEqual(d["equal_over_all_sensitivity_mm"],["-40","40"])
        self.assertFalse(d["physical_measured"])

if __name__=="__main__":
    if sys.argv[1:]==["report"]:
        print(json.dumps(audit(BASE),sort_keys=True))
    else:
        unittest.main(verbosity=2)
