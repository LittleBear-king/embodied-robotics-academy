"""A tiny input/output audit ledger. No library, training, hardware or files."""
from dataclasses import dataclass, replace
from fractions import Fraction as Q
from itertools import permutations, product
import json
import sys
import unittest

V = "paper-reward-log-v1"
PLAN = {("A",1): 2, ("B",7): 1, ("A",2): 2}


@dataclass(frozen=True)
class Row:
    lane: str
    epoch: int
    seq: int
    ms: int
    progress_mm: int
    exposure_mm_ms: int
    event_count: int
    raw_q: int
    adjusted_q: int
    outcome: str = "active"
    version: str = V


ROWS = (Row("A",1,0,20,6,40,0,16,8),
        Row("A",1,1,20,0,0,1,0,0,"success"),
        Row("B",7,0,10,0,0,0,0,0,"truncated"),
        Row("A",2,0,10,8,0,0,32,8))
TWIN = (Row("A",1,0,20,0,0,1,0,0),
        Row("A",1,1,20,4,0,0,16,8,"success"),
        *ROWS[2:])


def check(r, last):
    if r.version != V:
        return "wrong_version"
    if any(type(x) is not int for x in
           (r.ms,r.progress_mm,r.exposure_mm_ms,r.event_count,r.raw_q,r.adjusted_q)):
        return "bad_number"
    if r.ms<=0 or r.exposure_mm_ms<0 or r.event_count not in (0,1):
        return "bad_range"
    if (r.outcome not in ("success","truncated","failed") if last else r.outcome!="active"):
        return "bad_outcome"
    if r.raw_q != 4*r.progress_mm-r.exposure_mm_ms//5 or r.exposure_mm_ms%5:
        return "bad_raw"
    if r.raw_q%2 or r.adjusted_q != max(-8,min(8,r.raw_q//2)):
        return "bad_adjusted"
    return "adopted"


def ledger(rows, plan=PLAN):
    result = {}
    packets = {(l,e,i): [] for (l,e),n in plan.items() for i in range(n)}
    outsider = 0
    for r in rows:
        k = (r.lane,r.epoch,r.seq)
        if k in packets:
            packets[k].append(r)
        else:
            outsider += 1
    counts = {}
    end = {}
    for (l,e),n in sorted(plan.items()):
        trace = []
        reasons = []
        for i in range(n):
            p = packets[l,e,i]
            why = "missing" if not p else "duplicate" if len(p)>1 else check(p[0], i==n-1)
            counts[why] = counts.get(why,0)+1
            reasons.append(why)
            if why=="adopted":
                trace.append(p[0])
        key = f"{l}:{e}"
        result[key] = reasons
        if len(trace)==n:
            end[key] = {"outcome":trace[-1].outcome, "steps":n, "ms":sum(r.ms for r in trace),
                        "raw":str(Q(sum(r.raw_q for r in trace),4)),
                        "adjusted":str(Q(sum(r.adjusted_q for r in trace),4)),
                        "progress_mm":sum(r.progress_mm for r in trace),
                        "exposure_mm_ms":sum(r.exposure_mm_ms for r in trace),
                        "event_count_diagnostic_only":sum(r.event_count for r in trace)}
    return {"slots":result,"slot_counts":counts,"unplanned_receipts":outsider,
            "completed":end,"planned_episodes":len(plan),
            "successes":sum(v["outcome"]=="success" for v in end.values())}


def report():
    return {"version":V,"units":{"duration":"ms","progress":"mm","exposure":"mm*ms",
                                 "raw_q":"1/4 reward","adjusted_q":"1/4 (dimensionless)"},
            "baseline":ledger(ROWS),"same_return_different_terms":ledger(TWIN),
            "damaged":ledger((replace(ROWS[0],adjusted_q=7),*ROWS[1:]))}


class Checks(unittest.TestCase):
    def test_rebuild_both_ledgers(self):
        r=ledger(ROWS)
        self.assertEqual(r["slot_counts"],{"adopted":4,"missing":1})
        self.assertEqual((r["planned_episodes"],len(r["completed"]),r["successes"]),(3,2,1))
        self.assertEqual(r["completed"]["A:1"]["raw"],"4")
        self.assertEqual(r["completed"]["A:1"]["adjusted"],"2")
        self.assertEqual(r["completed"]["B:7"]["raw"],"0")

    def test_same_total_not_same_reason(self):
        a,b=(ledger(t)["completed"]["A:1"] for t in (ROWS,TWIN))
        self.assertEqual((a["raw"],a["adjusted"]),(b["raw"],b["adjusted"]))
        self.assertEqual((a["progress_mm"],b["progress_mm"]),(6,4))
        self.assertEqual((a["exposure_mm_ms"],b["exposure_mm_ms"]),(40,0))

    def test_invalid_marked_and_no_partial_total(self):
        for field,value,why in (("raw_q",8,"bad_raw"),("adjusted_q",7,"bad_adjusted"),
                                ("version","new","wrong_version"),("ms",False,"bad_number"),
                                ("event_count",2,"bad_range"),("outcome","success","bad_outcome")):
            out=ledger((replace(ROWS[0],**{field:value}),*ROWS[1:]))
            self.assertEqual(out["slots"]["A:1"][0],why)
            self.assertNotIn("A:1",out["completed"])

    def test_replay_arrival_and_identity(self):
        for p in permutations(ROWS):
            self.assertEqual(ledger(p),ledger(ROWS))
        other=replace(ROWS[0],epoch=5)
        out=ledger((other,*ROWS,ROWS[0]))
        self.assertEqual(out["unplanned_receipts"],1)
        self.assertEqual(out["slots"]["A:1"][0],"duplicate")

    def test_false_completion(self):
        self.assertFalse(ledger((ROWS[-1],))["completed"])
        self.assertNotIn("B:7",ledger((replace(ROWS[2],outcome="active"),))["completed"])

    def test_independent_arithmetic_grid(self):
        for dx,k in product(range(-8,9),range(9)):
            raw=Q(dx)-Q(k,2)
            scaled=raw/2
            expected=scaled if -2<=scaled<=2 else (2 if scaled>0 else -2)
            row=Row("A",1,0,5,dx,10*k,int(k>0),int(raw*4),int(expected*4),"success")
            out=ledger((row,),{("A",1):1})["completed"]["A:1"]
            self.assertEqual((out["raw"],out["adjusted"]),(str(raw),str(Q(expected))))


if __name__=="__main__":
    if sys.argv[1:]==["report"]:
        print(json.dumps(report(),sort_keys=True))
    else:
        unittest.main(verbosity=2)
