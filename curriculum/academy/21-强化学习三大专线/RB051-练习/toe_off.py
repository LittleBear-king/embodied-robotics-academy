"""Paper toe-off evidence only, no simulator, sensors, hardware or network."""
from dataclasses import dataclass, replace
from itertools import product, permutations
import json
import sys
import unittest

VERSION = "paper-toe-off-v1"
RUN = "duck-paper-run-A"
DT = 10
HIGH = 6
LOW = 2
FEET = ("L","R")

@dataclass(frozen=True)
class Sample:
    foot: str
    seq: int
    ms: int
    normal_n: int | None
    run: str = RUN
    contract: str = VERSION

def sample(foot, seq, value):
    return Sample(foot,seq,seq*DT,value)

def scan(foot, rows, planned):
    if foot not in FEET or type(planned) is not int or planned<1:
        raise ValueError("plan")
    positions={}
    for r in rows:
        if (r.foot,r.run,r.contract)!=(foot,RUN,VERSION):
            raise ValueError("identity")
        if type(r.seq) is not int or not 0 <= r.seq < planned or r.seq in positions:
            raise ValueError("slot")
        if type(r.ms) is not int or r.ms != r.seq*DT:
            raise ValueError("clock")
        if r.normal_n is not None and (type(r.normal_n) is not int or r.normal_n<0):
            raise ValueError("normal")
        positions[r.seq]=r.normal_n
    state="unknown"
    high_streak=low_streak=0
    last_high=first_low=None
    events=[]
    gaps=[]
    for i in range(planned):
        force=positions.get(i)
        if force is None:
            gaps.append(i)
            state="unknown"
            high_streak=low_streak=0
            last_high=first_low=None
        elif force >= HIGH:
            high_streak+=1
            low_streak=0
            last_high=i
            first_low=None
            if high_streak>=2:
                state="supported"
        elif force <= LOW:
            high_streak=0
            if state=="supported":
                if low_streak==0:
                    first_low=i
                low_streak+=1
                if low_streak==2:
                    events.append(dict(foot=foot,witness_bracket_ms=[last_high*DT,first_low*DT],
                                        confirmed_ms=i*DT))
                    state="released"
                    low_streak=0
                    first_low=None
        else:
            high_streak=low_streak=0
            first_low=None
    return dict(state=state,events=events,gap_slots=gaps)

L=(7,6,4,2,1,7,6,None,1,0,7,6,2,2)
R=(1,2,6,6,2,4,2,2,3,6,6,6,4,3)

def report():
    return dict(version=VERSION, units={"force":"N","time":"ms"},dt_ms=DT,
                high_n=HIGH,low_n=LOW,
                tracks={foot:scan(foot,[sample(foot,i,x) for i,x in enumerate(xs)],len(xs))
                        for foot,xs in zip(FEET,(L,R))})

class Verify(unittest.TestCase):
    def test_fixed(self):
        r=report()["tracks"]
        self.assertEqual(r["L"]["events"],
              [dict(foot="L",witness_bracket_ms=[10,30],confirmed_ms=40),
               dict(foot="L",witness_bracket_ms=[110,120],confirmed_ms=130)])
        self.assertEqual(r["L"]["gap_slots"],[7])
        self.assertEqual(r["R"]["events"],
              [dict(foot="R",witness_bracket_ms=[30,60],confirmed_ms=70)])

    def test_threshold_grid_independent(self):
        cases=0
        for a,b,c in product((0,2,3,5,6,8),repeat=3):
            rows=[sample("L",i,k) for i,k in enumerate((6,6,a,b,c))]
            event=scan("L",rows,5)["events"]
            expected=30 if max(a,b)<=2 else (40 if max(b,c)<=2 else None)
            self.assertEqual([x["confirmed_ms"] for x in event],
                             [] if expected is None else [expected])
            cases+=1
        self.assertEqual(cases,216)

    def test_no_fabricated_release(self):
        for values in ((0,1,2,0),(7,7,None,0,0),(7,7,2,None,2)):
            rows=[sample("L",i,x) for i,x in enumerate(values)]
            self.assertEqual(scan("L",rows,len(values))["events"],[])
        sparse=[sample("R",i,x) for i,x in enumerate((6,6,1,0)) if i!=2]
        res=scan("R",sparse,4)
        self.assertEqual((res["events"],res["gap_slots"]),([],[2]))

    def test_arrival_permuted(self):
        rows=[sample("R",i,k) for i,k in enumerate((6,6,4,2,2))]
        expected=scan("R",rows,5)
        for p in permutations(rows):
            self.assertEqual(scan("R",p,5),expected)

    def test_identity_and_clock(self):
        a=sample("L",0,6)
        for kw in ({"foot":"R"},{"run":"other"},{"contract":"future"},{"seq":True},
                   {"ms":1},{"normal_n":-1},{"normal_n":True}):
            with self.assertRaises(ValueError):
                scan("L",[replace(a,**kw)],2)
        with self.assertRaises(ValueError):
            scan("L",[a,a],2)

    def test_rearm_requires_two_highs(self):
        values=(6,6,2,2,6,2,2,6,7,2,2)
        rows=[sample("L",i,v) for i,v in enumerate(values)]
        self.assertEqual([e["confirmed_ms"] for e in scan("L",rows,len(rows))["events"]],
                         [30,100])

if __name__=="__main__":
    if sys.argv[1:]==["report"]:
        print(json.dumps(report(),sort_keys=True))
    else:
        unittest.main(verbosity=2)
