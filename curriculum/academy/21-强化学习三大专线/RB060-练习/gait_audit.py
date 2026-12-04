"""Offline evidence inventory. Receipts are completely synthetic."""
from dataclasses import dataclass, replace
from itertools import product, permutations
import json
import sys
import unittest

VERSION="paper-gait-audit-v1"
RUN="demo-run-A"
ASSET="synthetic-asset-A"
CLOCK="paper-common-ms"
WINDOW="half-open-paper-window-v1"
KINDS={
    "toe_off": ("foot-normal","N|ms"),
    "mirror": ("body-world-pair","mm"),
    "clearance": ("terrain-forward-up","mm|ms"),
    "energy_impulse": ("dc-boundary-and-normal","mJ|mN*s"),
    "turn": ("body-forward-left","mm|rad"),
    "response": ("body-forward","mm/s|ms"),
    "terrain": ("terrain-forward-up","mm"),
    "friction": ("contact-tangent","1|mm/s"),
    "goal_guard": ("body-forward-up","mm|ms"),
}
STATES={"known","not_applicable","unknown","paper_low"}

@dataclass(frozen=True)
class Receipt:
    kind: str
    frame: str
    units: str
    state: str="known"
    run: str=RUN
    asset: str=ASSET
    clock: str=CLOCK
    window: str=WINDOW
    origin: str="paper_fixture"
    version: str=VERSION

def make(kind,state="known"):
    return Receipt(kind,*KINDS[kind],state)

def audit(rows):
    by_kind={k:[] for k in KINDS}
    rejected=[]
    for r in rows:
        if r.kind not in KINDS:
            rejected.append((r.kind,"unknown-kind"))
            continue
        if (r.run,r.asset,r.clock,r.window,r.origin,r.version)!=(
                RUN,ASSET,CLOCK,WINDOW,"paper_fixture",VERSION):
            rejected.append((r.kind,"wrong-scope"))
            continue
        if (r.frame,r.units)!=KINDS[r.kind]:
            rejected.append((r.kind,"wrong-frame-or-unit"))
            continue
        if r.state not in STATES or r.state=="paper_low" and r.kind!="goal_guard":
            rejected.append((r.kind,"invalid-state"))
            continue
        by_kind[r.kind].append(r.state)
    states={k:("missing" if not x else x[0] if len(x)==1 else "conflict")
            for k,x in by_kind.items()}
    if states["goal_guard"]=="paper_low":
        summary="paper_low_witness_retained"
    elif all(s=="known" for s in states.values()):
        summary="paper_bundle_complete"
    else:
        summary="paper_bundle_not_complete"
    return dict(contract=VERSION,summary=summary,catalog=states,
                rejected=sorted(rejected),planned=len(KINDS),
                conflicts={k:sorted(by_kind[k]) for k,v in states.items() if v=="conflict"},
                allow_hardware=False)

BASE=tuple(make(k) for k in KINDS)
MIXED=(BASE[0],replace(BASE[1],frame="world"),replace(BASE[2],asset="other-asset"),
       BASE[3],BASE[3],BASE[4],replace(BASE[5],clock="device-clock"),
       make("terrain","unknown"),make("friction","not_applicable"),make("goal_guard","paper_low"))

def report():
    return dict(complete=audit(BASE),mixed=audit(MIXED))

class Verify(unittest.TestCase):
    def test_fixed(self):
        d=report()
        self.assertEqual(d["complete"]["summary"],"paper_bundle_complete")
        self.assertFalse(d["complete"]["allow_hardware"])
        m=d["mixed"]
        self.assertEqual(m["summary"],"paper_low_witness_retained")
        self.assertEqual(m["catalog"]["energy_impulse"],"conflict")
        self.assertEqual(m["catalog"]["terrain"],"unknown")
        self.assertEqual(m["catalog"]["friction"],"not_applicable")
        self.assertEqual(len(m["rejected"]),3)

    def test_independent_grid(self):
        cases=0
        arms=("valid","missing","foreign","double")
        for guard,d,e in product(("known","unknown","paper_low"),arms,arms):
            rows=[r for r in BASE if r.kind not in ("goal_guard","toe_off","mirror")]
            rows.append(make("goal_guard",guard))
            for kind,label in (("toe_off",d),("mirror",e)):
                if label=="valid":
                    rows.append(make(kind))
                elif label=="foreign":
                    rows.append(replace(make(kind),run="other"))
                elif label=="double":
                    rows.extend((make(kind),make(kind)))
            ref="paper_low_witness_retained" if guard=="paper_low" else (
                "paper_bundle_complete" if (guard,d,e)==("known","valid","valid")
                else "paper_bundle_not_complete")
            self.assertEqual(audit(rows)["summary"],ref)
            cases+=1
        self.assertEqual(cases,48)

    def test_bad_origin_and_schema(self):
        for kw in ({"origin":"runtime"},{"run":"other"},{"asset":"wrong"},
                   {"window":"other"},{"version":"v2"},{"units":"seconds"}):
            a=audit((replace(BASE[0],**kw),)+BASE[1:])
            self.assertEqual(a["catalog"]["toe_off"],"missing")
            self.assertEqual(len(a["rejected"]),1)

    def test_bad_family_and_unexpected_state(self):
        a=audit((replace(BASE[0],kind="mystery"),replace(BASE[1],state="paper_low")))
        self.assertEqual(a["rejected"],[("mirror","invalid-state"),("mystery","unknown-kind")])
        self.assertFalse(a["allow_hardware"])

    def test_no_unobserved_promotion(self):
        x=tuple(r if r.kind!="goal_guard" else replace(r,state="unknown") for r in BASE)
        self.assertEqual(audit(x)["summary"],"paper_bundle_not_complete")
        conflict=audit(BASE+(make("goal_guard","paper_low"),))
        self.assertEqual(conflict["catalog"]["goal_guard"],"conflict")
        self.assertEqual(conflict["conflicts"]["goal_guard"],["known","paper_low"])
        self.assertNotEqual(conflict["summary"],"paper_bundle_complete")

    def test_order(self):
        expected=audit(MIXED)
        for prefix in permutations(MIXED[:4]):
            self.assertEqual(audit(prefix+MIXED[4:]),expected)

if __name__=="__main__":
    if sys.argv[1:]==["report"]:
        print(json.dumps(report(),sort_keys=True))
    else:
        unittest.main(verbosity=2)
