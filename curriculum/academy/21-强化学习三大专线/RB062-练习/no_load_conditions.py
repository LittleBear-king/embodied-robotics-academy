"""Paper no-load evidence fixture. No devices, motor commands, simulation or I/O."""
from dataclasses import dataclass, replace
from fractions import Fraction as Q
from itertools import product, permutations
import json
import sys
import unittest

VERSION="paper-no-load-v1"
DT=10
SLOTS=4
TARGET=100
BAND=5

@dataclass(frozen=True)
class Plan:
    run: str
    direction: int
    external_load: str="removed_verified_paper"
    fixture: str="paper-free-output-v1"
    supply: str="paper-supply-A"
    thermal: str="paper-stable-ambient-A"
    version: str=VERSION

@dataclass(frozen=True)
class Sample:
    run: str
    slot: int
    ms: int
    output_speed_tag: int | None
    bus_current_ma: int | None
    clock: str="paper-common-ms"
    scope: str="paper-dc-boundary-v1"
    version: str=VERSION

def make(run,speeds,currents):
    return tuple(Sample(run,i,i*DT,a,b) for i,(a,b) in enumerate(zip(speeds,currents)))

def result(state,*,band=None,plateau=None,whole=None,gaps=()):
    return dict(state=state,plateau_speed_band=band,plateau_current_ma=plateau,
                whole_current_ma=whole,gaps=list(gaps))

def evaluate(p,rows):
    if type(p.direction) is not int or p.direction not in (-1,1):
        return result("incompatible")
    if (p.fixture,p.supply,p.thermal,p.version)!=(
        "paper-free-output-v1","paper-supply-A","paper-stable-ambient-A",VERSION):
        return result("incompatible")
    if p.external_load=="unknown":
        return result("unknown_fixture")
    if p.external_load!="removed_verified_paper":
        return result("out_of_scope")
    indexed={}
    for s in rows:
        if (s.run,s.clock,s.scope,s.version)!=(p.run,"paper-common-ms","paper-dc-boundary-v1",VERSION):
            return result("incompatible")
        if type(s.slot) is not int or not 0<=s.slot<SLOTS or s.slot in indexed:
            return result("incompatible")
        if type(s.ms) is not int or s.ms!=DT*s.slot:
            return result("incompatible")
        if any(v is not None and type(v) is not int for v in (s.output_speed_tag,s.bus_current_ma)):
            return result("incompatible")
        indexed[s.slot]=(s.output_speed_tag,s.bus_current_ma)
    observable=tuple(indexed.get(k,(None,None)) for k in range(SLOTS))
    expected=p.direction*TARGET
    window=observable[2:4]
    gaps=[k for k,(a,b) in enumerate(observable) if a is None or b is None]
    all_current=[b for a,b in observable]
    whole=str(Q(sum(all_current),SLOTS)) if None not in all_current else None
    misses=[a for a,b in window if a is not None and abs(a-expected)>BAND]
    if misses:
        return result("not_in_band",band=False,whole=whole,gaps=gaps)
    if any(a is None for a,b in window):
        return result("unknown_window",whole=whole,gaps=gaps)
    if any(b is None for a,b in window):
        return result("unknown_current",band=True,whole=whole,gaps=gaps)
    average=str(Q(sum(b for a,b in window),len(window)))
    return result("paper_plateau_current",band=True,plateau=average,whole=whole,gaps=gaps)

PLUS=make("P+",(0,98,100,100),(140,100,90,90))
MINUS=make("P-",(0,-101,-100,-100),(135,95,92,92))
DRIFT=make("D",(0,98,100,94),(140,100,90,90))

def report():
    return dict(contract=VERSION,physical_test=False,dt_ms=DT,
                speed_unit="paper-output-rpm",current_unit="mA",
                forward=evaluate(Plan("P+",1),PLUS),
                reverse=evaluate(Plan("P-",-1),MINUS),
                drift=evaluate(Plan("D",1),DRIFT),
                current_gap=evaluate(Plan("P+",1),PLUS[:3]+(replace(PLUS[3],bus_current_ma=None),)),
                unknown_load=evaluate(Plan("P+",1,external_load="unknown"),PLUS),
                attached=evaluate(Plan("P+",1,external_load="attached"),PLUS))

class Verify(unittest.TestCase):
    def test_fixed(self):
        r=report()
        self.assertEqual((r["forward"]["whole_current_ma"],r["reverse"]["whole_current_ma"]),
                         ("105","207/2"))
        self.assertEqual((r["forward"]["plateau_current_ma"],r["reverse"]["plateau_current_ma"]),
                         ("90","92"))
        self.assertEqual((r["drift"]["state"],r["unknown_load"]["state"],r["attached"]["state"]),
                         ("not_in_band","unknown_fixture","out_of_scope"))

    def test_independent_band_grid(self):
        cases=0
        for sign,a,b,c,d in product((-1,1),(94,95,100,105,106,None),
                                    (94,95,100,105,106,None),(90,None),(90,None)):
            x=make("T",(0,100,None if a is None else sign*a,None if b is None else sign*b),
                   (100,100,c,d))
            out=evaluate(Plan("T",sign),x)
            if 94 in (a,b) or 106 in (a,b):
                ref="not_in_band"
            elif None in (a,b):
                ref="unknown_window"
            else:
                ref="unknown_current" if None in (c,d) else "paper_plateau_current"
            self.assertEqual(out["state"],ref)
            cases+=1
        self.assertEqual(cases,288)

    def test_early_gap_does_not_erase_plateau(self):
        r=evaluate(Plan("P+",1),PLUS[1:])
        self.assertIsNone(r["whole_current_ma"])
        self.assertEqual(r["plateau_current_ma"],"90")

    def test_current_missing_not_zero(self):
        r=report()["current_gap"]
        self.assertEqual(r["state"],"unknown_current")
        self.assertTrue(r["plateau_speed_band"])
        self.assertIsNone(r["plateau_current_ma"])

    def test_identity_and_boundary(self):
        a=Plan("P+",1)
        for kw in ({"run":"else"},{"ms":40},{"scope":"phase-current"},{"version":"new"},
                   {"clock":"different"},{"output_speed_tag":True}):
            self.assertEqual(evaluate(a,(replace(PLUS[0],**kw),)+PLUS[1:])["state"],"incompatible")
        self.assertEqual(evaluate(a,PLUS+(PLUS[0],))["state"],"incompatible")
        self.assertEqual(evaluate(replace(a,thermal="warm"),PLUS)["state"],"incompatible")

    def test_arrival_reorder(self):
        a=Plan("P-",-1)
        expected=evaluate(a,MINUS)
        for p in permutations(MINUS):
            self.assertEqual(evaluate(a,p),expected)

if __name__=="__main__":
    if sys.argv[1:]==["report"]:
        print(json.dumps(report(),sort_keys=True))
    else:
        unittest.main(verbosity=2)
