"""Synthetic step-evidence fixture, not a device/control benchmark."""
from dataclasses import dataclass, replace
from itertools import product, permutations
import json
import sys
import unittest

VERSION="paper-speed-response-v1"
CLOCK="paper-common-ms"
DT=10
START=100
COUNT=8
TARGET=100

@dataclass(frozen=True)
class Command:
    trial: str
    issued_ms: int=90
    accepted_ms: int=100
    effective_ms: int=110
    target_mm_s: int=TARGET
    clock: str=CLOCK
    version: str=VERSION

@dataclass(frozen=True)
class Sample:
    trial: str
    slot: int
    stamp_ms: int
    speed_mm_s: int | None
    clock: str=CLOCK
    version: str=VERSION

def series(trial,values):
    return tuple(Sample(trial,i,START+DT*i,v) for i,v in enumerate(values))

def evaluate(c,rows):
    if (c.clock,c.version,c.target_mm_s)!=(CLOCK,VERSION,TARGET):
        raise ValueError("command-contract")
    if any(type(x) is not int for x in (c.issued_ms,c.accepted_ms,c.effective_ms,c.target_mm_s)):
        raise ValueError("command-type")
    if not 0<=c.issued_ms<=c.accepted_ms<=c.effective_ms or c.effective_ms!=110:
        raise ValueError("command-times")
    data={}
    for r in rows:
        if (r.trial,r.clock,r.version)!=(c.trial,CLOCK,VERSION):
            raise ValueError("identity")
        if type(r.slot) is not int or not 0<=r.slot<COUNT or r.slot in data:
            raise ValueError("slot")
        if type(r.stamp_ms) is not int or r.stamp_ms!=START+DT*r.slot:
            raise ValueError("stamp")
        if r.speed_mm_s is not None and type(r.speed_mm_s) is not int:
            raise ValueError("speed")
        data[r.slot]=r.speed_mm_s
    after={START+DT*i:data.get(i) for i in range(COUNT) if START+DT*i>=c.effective_ms}
    missing=[i for i,v in after.items() if v is None]
    known=[v for v in after.values() if v is not None]
    def crossing(threshold):
        t=next((t for t,v in after.items() if v is not None and v>=threshold),None)
        if t is None:
            return dict(stamp_ms=None,since_effective_ms=None,since_issue_ms=None,
                        local_bracket_ms=None,earlier_gap=bool(missing))
        prev=after.get(t-DT)
        return dict(stamp_ms=t,since_effective_ms=t-c.effective_ms,
                    since_issue_ms=t-c.issued_ms,
                    local_bracket_ms=[t-DT,t] if prev is not None and prev<threshold else None,
                    earlier_gap=any(x<t for x in missing))
    def band(v):
        return v is not None and 95<=v<=105
    begin=next((t for t,v in after.items() if band(v) and band(after.get(t+DT))),None)
    confirm=begin+DT if begin is not None else None
    tail=([v for t,v in after.items() if t>confirm] if confirm is not None else [])
    return dict(onset=crossing(10),rise90=crossing(90),
                first_two_band_start_ms=begin,first_two_band_confirm_ms=confirm,
                later_band_exit_observed=any(v is not None and not band(v) for v in tail),
                later_band_unknown=any(v is None for v in tail),
                observed_peak_mm_s=max(known,default=None),
                complete_grid_peak_mm_s=max(known) if known and not missing else None,
                missing_after_ms=missing)

A=series("A",(0,0,20,90,110,100,100,100))
B=series("B",(0,0,0,20,90,100,100,100))

def report():
    return dict(contract=VERSION,clock=CLOCK,dt_ms=DT,target_mm_s=TARGET,
                command_ms=[90,100,110],A=evaluate(Command("A"),A),
                B=evaluate(Command("B"),B),
                A_gap=evaluate(Command("A"),A[:2]+A[3:]))

class Verify(unittest.TestCase):
    def test_fixed(self):
        d=report()
        a,b=d["A"],d["B"]
        self.assertEqual((a["onset"]["since_effective_ms"],b["onset"]["since_effective_ms"]),(10,20))
        self.assertEqual((a["rise90"]["stamp_ms"],b["rise90"]["stamp_ms"]),(130,140))
        self.assertEqual((a["first_two_band_confirm_ms"],b["first_two_band_confirm_ms"]),(160,160))
        self.assertEqual((a["complete_grid_peak_mm_s"],b["complete_grid_peak_mm_s"]),(110,100))

    def test_grid_oracle(self):
        n=0
        for a,b,c,d in product((0,10,89,90,95,106),repeat=4):
            x=(a,b,c,d)
            y=evaluate(Command("T"),series("T",(0,0,*x,0,0)))
            idx=next((j for j,v in enumerate(x,2) if 90<=v),None)
            self.assertEqual(y["rise90"]["stamp_ms"],None if idx is None else START+idx*DT)
            hits=[j for j in range(3) if {x[j],x[j+1]}=={95}]
            self.assertEqual(y["first_two_band_confirm_ms"],None if not hits else 130+hits[0]*DT)
            n+=1
        self.assertEqual(n,1296)

    def test_gap_is_not_zero(self):
        a=report()["A_gap"]
        self.assertEqual(a["missing_after_ms"],[120])
        self.assertTrue(a["onset"]["earlier_gap"])
        self.assertIsNone(a["onset"]["local_bracket_ms"])
        self.assertIsNone(a["complete_grid_peak_mm_s"])
        self.assertEqual(a["first_two_band_confirm_ms"],160)

    def test_exit_and_unknown_after_confirmation(self):
        x=series("T",(0,0,100,100,107,None,100,100))
        y=evaluate(Command("T"),x)
        self.assertEqual(y["first_two_band_confirm_ms"],130)
        self.assertTrue(y["later_band_exit_observed"])
        self.assertTrue(y["later_band_unknown"])

    def test_reject_mixed_inputs(self):
        for kw in ({"trial":"B"},{"stamp_ms":109},{"clock":"other"},
                   {"version":"else"},{"speed_mm_s":False}):
            with self.assertRaises(ValueError):
                evaluate(Command("A"),(replace(A[0],**kw),)+A[1:])
        with self.assertRaises(ValueError):
            evaluate(Command("A"),A+(A[-1],))
        with self.assertRaises(ValueError):
            evaluate(Command("A",accepted_ms=111),A)

    def test_reorder_prefix(self):
        expected=evaluate(Command("B"),B)
        for p in permutations(B[:4]):
            self.assertEqual(evaluate(Command("B"),p+B[4:]),expected)

if __name__=="__main__":
    if sys.argv[1:] == ["report"]:
        print(json.dumps(report(),sort_keys=True))
    else:
        unittest.main(verbosity=2)
