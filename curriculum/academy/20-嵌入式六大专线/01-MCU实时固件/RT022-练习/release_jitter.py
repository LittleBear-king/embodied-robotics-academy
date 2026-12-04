"""Offline synthetic periodic timestamps; no live clocks or interfaces."""
from dataclasses import dataclass, replace
from itertools import permutations, product
import json
import sys
import unittest


@dataclass(frozen=True)
class Row:
    seq: int
    stamp: int
    error: int = 0
    epoch: str = "one"
    clock: str = "paper-us"


def abs_bounds(lo, hi):
    return 0 if lo<=0<=hi else min(abs(lo),abs(hi)),max(abs(lo),abs(hi))


def describe(items, expected):
    if not items:
        return {"expected":expected,"observed":0,"p50_abs_nominal":None,"p95_abs_nominal":None,
                "worst_nominal":None,"observed_max_abs_bounds":None,"global_max_abs_upper":None,
                "potential_worst_keys":[]}
    magnitudes=sorted(abs(n) for _,n,_,_ in items)
    n=len(items)
    key,v,_,_=min(items,key=lambda x:(-abs(x[1]),x[0]))
    per=[(k,*abs_bounds(lo,hi)) for k,_,lo,hi in items]
    lo=max(a for _,a,_ in per)
    hi=max(b for _,_,b in per)
    return {"expected":expected,"observed":n,"p50_abs_nominal":magnitudes[(50*n+99)//100-1],
        "p95_abs_nominal":magnitudes[(95*n+99)//100-1],"worst_nominal":[key,v],
        "observed_max_abs_bounds":[lo,hi],"global_max_abs_upper":hi if n==expected else None,
        "potential_worst_keys":[key for key,_,b in per if b>=lo]}


def ledger(rows, n, start, period):
    if (any(type(v) is not int for v in (n,start,period)) or n<1 or period<1):
        raise ValueError("invalid schedule")
    seen={}
    ignored={"foreign":0,"duplicate":0}
    for r in rows:
        if any(type(v) is not int for v in (r.seq,r.stamp,r.error)) or r.error<0:
            raise ValueError("invalid sample")
        if r.epoch!="one" or r.clock!="paper-us":
            ignored["foreign"]+=1
            continue
        if not 0<=r.seq<n:
            raise ValueError("outside expected index range")
        if r.seq in seen:
            if seen[r.seq]!=r:
                raise ValueError("conflicting release sample")
            ignored["duplicate"]+=1
        else:
            seen[r.seq]=r
    keys=sorted(seen)
    if any(seen[l].stamp>=seen[r].stamp for l,r in zip(keys,keys[1:])):
        raise ValueError("nonmonotonic center in this teaching contract")
    phases=[]
    intervals=[]
    for k in keys:
        r=seen[k]
        e=r.stamp-(start+k*period)
        phases.append((k,e,e-r.error,e+r.error))
        if k-1 in seen:
            q=seen[k-1]
            d=r.stamp-q.stamp-period
            intervals.append((k,d,d-r.error-q.error,d+r.error+q.error))
    return {"missing_cycles":[i for i in range(n) if i not in seen],"ignored":ignored,
            "phase_rows":phases,"period_rows_end_index":intervals,
            "phase":describe(phases,n),"period_deviation":describe(intervals,n-1)}


BASE=[Row(k,r) for k,r in enumerate((2,12,22,38,41,52,62,72))]


def report():
    bob=[replace(r,error=2 if r.seq in (3,4) else 1) for r in BASE]
    return {"full":ledger(BASE,8,0,10),
            "constant_phase":ledger([Row(i,2+10*i) for i in range(8)],8,0,10),
            "missing_peak":ledger([r for r in BASE if r.seq!=3],8,0,10),
            "uncertain":ledger(bob,8,0,10),
            "extra_noise":ledger(BASE+[BASE[0],replace(BASE[3],epoch="old")],8,0,10)}


class Tests(unittest.TestCase):
    def test_fixed(self):
        r=report()
        self.assertEqual(r["full"]["phase"]["worst_nominal"],[3,8])
        self.assertEqual(r["full"]["period_deviation"]["worst_nominal"],[4,-7])
        self.assertEqual(r["full"]["phase"]["p95_abs_nominal"],8)
        self.assertEqual(r["constant_phase"]["period_deviation"]["p95_abs_nominal"],0)
        self.assertEqual(r["constant_phase"]["phase"]["p95_abs_nominal"],2)
        self.assertEqual(r["missing_peak"]["phase"]["worst_nominal"],[0,2])
        self.assertIsNone(r["missing_peak"]["phase"]["global_max_abs_upper"])
        self.assertEqual(r["missing_peak"]["period_deviation"]["observed"],5)
        self.assertEqual(r["uncertain"]["phase"]["observed_max_abs_bounds"],[6,10])
        self.assertEqual(r["uncertain"]["period_deviation"]["observed_max_abs_bounds"],[3,11])
        self.assertEqual(r["extra_noise"]["ignored"],{"foreign":1,"duplicate":1})

    def test_integer_interval_enumeration(self):
        for e0,e1,u0,u1 in product(range(-3,4),range(-3,4),range(3),range(3)):
            out=ledger([Row(0,e0,u0),Row(1,20+e1,u1)],2,0,20)
            phase=[]
            delta=[]
            for a,b in product(range(e0-u0,e0+u0+1),range(e1-u1,e1+u1+1)):
                phase.append(max(abs(a),abs(b)))
                delta.append(abs(b-a))
            self.assertEqual(out["phase"]["observed_max_abs_bounds"],[min(phase),max(phase)])
            self.assertEqual(out["period_deviation"]["observed_max_abs_bounds"],[min(delta),max(delta)])

    def test_order_missing_and_wrong_domain(self):
        base=BASE[:4]
        expected=ledger(base,8,0,10)
        for order in permutations(base):
            self.assertEqual(ledger(order,8,0,10),expected)
        row=ledger([replace(BASE[0],clock="other")],8,0,10)
        self.assertIsNone(row["phase"]["worst_nominal"])
        self.assertEqual(row["ignored"]["foreign"],1)

    def test_bad_witnesses(self):
        for xs in ([Row(1,21),Row(1,22)],[Row(1,0),Row(0,1)],[Row(True,2)],[Row(0,2,-1)]):
            with self.assertRaises(ValueError):
                ledger(xs,8,0,10)


if __name__=="__main__":
    if sys.argv[1:]==["report"]:
        print(json.dumps(report(),sort_keys=True))
    else:
        unittest.main(verbosity=2)
