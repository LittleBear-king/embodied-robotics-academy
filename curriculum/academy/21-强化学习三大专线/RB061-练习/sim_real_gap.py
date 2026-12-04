"""Synthetic pairwise interval audit; no simulator, physical robot or data I/O."""
from dataclasses import dataclass, replace
from itertools import product
import json
import sys
import unittest

VERSION="paper-sim-real-gap-v1"
FRAME="paper-body-forward"
CLOCK="paper-aligned-local-time"
FIELDS={"latency":("ms","applied-to-rise90"),"speed":("mm/s","fixed-post-step-window")}
DOMAINS=("model","entity_proxy")

@dataclass(frozen=True)
class Receipt:
    trial: str
    metric: str
    domain: str
    bounds: tuple | None
    unit: str
    event: str
    frame: str=FRAME
    clock: str=CLOCK
    command: str="paper-step-A"
    context: str="paper-flat-asset-pair-v1"
    source: str="synthetic"
    version: str=VERSION

def row(t,m,d,b):
    u,e=FIELDS[m]
    return Receipt(t,m,d,b,u,e)

def compare(trial,metric,rows):
    unit,event=FIELDS[metric]
    data={}
    for r in rows:
        if (r.trial,r.metric,r.unit,r.event,r.frame,r.clock,
            r.command,r.context,r.source,r.version)!=(
                trial,metric,unit,event,FRAME,CLOCK,"paper-step-A",
                "paper-flat-asset-pair-v1","synthetic",VERSION):
            return dict(state="incompatible", delta=None, sign=None)
        if r.domain not in DOMAINS or r.domain in data:
            return dict(state="incompatible", delta=None, sign=None)
        if r.bounds is not None:
            if (type(r.bounds) is not tuple or len(r.bounds)!=2
                or any(type(v) is not int for v in r.bounds)
                or r.bounds[0]>r.bounds[1]
                or metric=="latency" and r.bounds[0]<0):
                return dict(state="incompatible", delta=None, sign=None)
        data[r.domain]=r.bounds
    a,b=(data.get(x) for x in DOMAINS)
    if a is None or b is None:
        return dict(state="unknown_missing",delta=None,sign=None)
    lo,hi=b[0]-a[1],b[1]-a[0]
    return dict(state="comparable_paper",delta=[lo,hi],
                sign="positive" if lo>0 else "negative" if hi<0 else "zero_included")

def plan_case(t,m,a,b):
    return row(t,m,"model",a),row(t,m,"entity_proxy",b)

def report():
    t=plan_case("P1","latency",(19,21),(27,33))
    v=plan_case("P1","speed",(49,51),(39,43))
    s=plan_case("P2","speed",(45,52),(47,53))
    w=plan_case("P3","latency",(15,17),(30,32))
    w=(w[0],replace(w[1],event="issue-to-rise90"))
    return dict(contract=VERSION,physical_measured=False,comparison="entity_proxy_minus_model",
                cases=dict(P1_delay=compare("P1","latency",t),P1_speed=compare("P1","speed",v),
                           P2_speed=compare("P2","speed",s),P3_bad=compare("P3","latency",w),
                           P4_missing=compare("P4","speed",plan_case("P4","speed",(48,50),None))))

class Verify(unittest.TestCase):
    def test_fixed(self):
        d=report()["cases"]
        for key,bounds,sign in (("P1_delay",[6,14],"positive"),("P1_speed",[-12,-6],"negative"),
                                ("P2_speed",[-5,8],"zero_included")):
            self.assertEqual((d[key]["delta"],d[key]["sign"]),(bounds,sign))
        self.assertEqual((d["P3_bad"]["state"],d["P4_missing"]["state"]),
                         ("incompatible","unknown_missing"))

    def test_interval_grid_independent(self):
        cells=[(i,j) for i in range(6) for j in range(i,6)]
        for a,b in product(cells,cells):
            out=compare("P","speed",plan_case("P","speed",a,b))
            possible=[y-x for x,y in product(range(a[0],a[1]+1),range(b[0],b[1]+1))]
            self.assertEqual(out["delta"],[min(possible),max(possible)])
        self.assertEqual(len(cells)**2,441)

    def test_zero_included_not_equal(self):
        a=compare("P","speed",plan_case("P","speed",(10,12),(12,14)))
        self.assertEqual((a["delta"],a["sign"]),([0,4],"zero_included"))

    def test_context_mismatch(self):
        a,b=plan_case("P","latency",(10,10),(20,20))
        for kw in ({"trial":"Q"},{"unit":"s"},{"frame":"raw"},{"clock":"unset"},
                   {"command":"paper-step-B"},{"context":"unknown-load"},{"source":"runtime"}):
            self.assertEqual(compare("P","latency",(a,replace(b,**kw)))["state"],"incompatible")
        self.assertEqual(compare("P","latency",(a,b,b))["state"],"incompatible")

    def test_bad_bounds_and_reverse_arrival(self):
        a,b=plan_case("P","latency",(10,10),(12,13))
        for box in ((13,12),(-1,2),(True,2)):
            self.assertEqual(compare("P","latency",(a,replace(b,bounds=box)))["state"],"incompatible")
        self.assertEqual(compare("P","latency",(a,b)),compare("P","latency",(b,a)))

    def test_missing_not_zero(self):
        a,b=plan_case("P","speed",(10,12),None)
        self.assertIsNone(compare("P","speed",(a,b))["delta"])
        self.assertEqual(compare("P","speed",(a,b)),compare("P","speed",(a,)))

if __name__=="__main__":
    if sys.argv[1:]==["report"]:
        print(json.dumps(report(),sort_keys=True))
    else:
        unittest.main(verbosity=2)
