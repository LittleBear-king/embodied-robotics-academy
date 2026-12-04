"""Offline synthetic load/thermal stratification; no hardware or simulator."""
from dataclasses import dataclass, replace
from fractions import Fraction as Q
from itertools import product
import json
import sys
import unittest

VERSION="paper-load-temperature-v1"
ARM=("A","B")
CELLS=(("light","cool"),("light","warm"),("heavy","cool"),("heavy","warm"))
BINS={"cool":(20,30),"warm":(40,50)}
COUNTS={"A":(1,1,1,5),"B":(5,1,1,1)}
VALUES={"A":(80,100,120,150),"B":(85,110,125,155)}
EXPECTED={f"{arm}-{i}-{j}":(arm,load,temp)
          for arm in ARM for i,(load,temp) in enumerate(CELLS)
          for j in range(COUNTS[arm][i])}

@dataclass(frozen=True)
class Receipt:
    run: str
    arm: str
    load: str
    temp_bounds_c: tuple | None
    current_ma: int | None
    phase: str="paper-confirmed-plateau"
    fixture: str="paper-fixture"
    temp_location: str="paper-housing-location"
    version: str=VERSION

def bin_temp(box):
    if box is None:
        return None
    if (type(box) is not tuple or len(box)!=2 or
        any(type(x) is not int for x in box) or box[0]>box[1]):
        raise ValueError("interval")
    return next((k for k,(a,b) in BINS.items() if a<=box[0]<=box[1]<=b),None)

def assess(rows):
    states={}
    values={(arm,l,t):[] for arm in ARM for l,t in CELLS}
    for r in rows:
        if r.run not in EXPECTED or r.run in states:
            raise ValueError("run-id")
        arm,l,t=EXPECTED[r.run]
        if (r.arm,r.load,r.phase,r.fixture,r.temp_location,r.version)!=(
            arm,l,"paper-confirmed-plateau","paper-fixture","paper-housing-location",VERSION):
            states[r.run]="wrong_context"
            continue
        given=bin_temp(r.temp_bounds_c)
        if given!=t:
            states[r.run]="unverified_temperature" if given is None else "wrong_temperature_bin"
            continue
        if r.current_ma is None:
            states[r.run]="missing_current"
            continue
        if type(r.current_ma) is not int:
            raise ValueError("current")
        states[r.run]="adopted"
        values[arm,l,t].append(r.current_ma)
    for key in EXPECTED.keys()-states.keys():
        states[key]="missing_receipt"
    response={}
    for arm in ARM:
        obs=[i for l,t in CELLS for i in values[arm,l,t]]
        per={}
        for l,t in CELLS:
            a=values[arm,l,t]
            per[l+"/"+t]=str(Q(sum(a),len(a))) if a else None
        complete=len(obs)==sum(COUNTS[arm])
        response[arm]=dict(planned=sum(COUNTS[arm]), adopted=len(obs),observed_cell_means=per,
                           raw_mean_ma=str(Q(sum(obs),len(obs))) if obs else None,
                           equal_cell_mean_ma=str(sum(Q(x) for x in per.values())/4)
                                              if complete else None)
    return dict(contract=VERSION,physical_measured=False,results=response,states=states)

ROWS=tuple(Receipt(k,a,l,BINS[t],VALUES[a][CELLS.index((l,t))])
           for k,(a,l,t) in EXPECTED.items())

class Verify(unittest.TestCase):
    def test_fixed_reversal(self):
        r=assess(ROWS)["results"]
        self.assertEqual((r["A"]["raw_mean_ma"],r["B"]["raw_mean_ma"]),("525/4","815/8"))
        self.assertEqual((r["A"]["equal_cell_mean_ma"],r["B"]["equal_cell_mean_ma"]),("225/2","475/4"))
        for k in r["A"]["observed_cell_means"]:
            self.assertLess(Q(r["A"]["observed_cell_means"][k]),Q(r["B"]["observed_cell_means"][k]))

    def test_independent_temperature_oracle(self):
        cases=0
        for a,b in product(range(18,53),repeat=2):
            if a>b:
                continue
            members=set(range(a,b+1))
            want=("cool" if members<=set(range(20,31)) else
                  "warm" if members<=set(range(40,51)) else None)
            self.assertEqual(bin_temp((a,b)),want)
            cases+=1
        self.assertEqual(cases,630)

    def test_missing_or_uncertain_keeps_denominator(self):
        a=ROWS[0]
        for x,state in ((None,"missing_receipt"),(replace(a,temp_bounds_c=(29,31)),"unverified_temperature"),
                        (replace(a,current_ma=None),"missing_current")):
            out=assess((() if x is None else (x,))+ROWS[1:])
            self.assertEqual(out["states"][a.run],state)
            self.assertEqual((out["results"]["A"]["adopted"],out["results"]["A"]["planned"]),(7,8))
            self.assertIsNone(out["results"]["A"]["equal_cell_mean_ma"])

    def test_context_is_not_inferred(self):
        a=ROWS[0]
        for kw in ({"temp_location":"winding"},{"phase":"startup"},{"load":"heavy"},
                   {"fixture":"another"},{"arm":"B"},{"version":"v2"}):
            d=assess((replace(a,**kw),)+ROWS[1:])
            self.assertEqual(d["states"][a.run],"wrong_context")
        a=replace(a,temp_bounds_c=(40,42))
        self.assertEqual(assess((a,)+ROWS[1:])["states"][a.run],"wrong_temperature_bin")

    def test_bad_and_duplicate(self):
        for rows in ((replace(ROWS[0],temp_bounds_c=(31,29)),),
                     (replace(ROWS[0],current_ma=True),),ROWS+(ROWS[0],)):
            with self.assertRaises(ValueError):
                assess(rows)

    def test_order_and_distinct_from_real_measurement(self):
        self.assertEqual(assess(ROWS),assess(ROWS[::-1]))
        self.assertFalse(assess(ROWS)["physical_measured"])

if __name__=="__main__":
    if sys.argv[1:]==["report"]:
        print(json.dumps(assess(ROWS),sort_keys=True))
    else:
        unittest.main(verbosity=2)
