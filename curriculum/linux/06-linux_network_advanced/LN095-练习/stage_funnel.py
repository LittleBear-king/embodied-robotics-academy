"""Frozen synthetic stage ledger; no files, clocks, interfaces, or real captures."""
from dataclasses import dataclass, replace
from fractions import Fraction as Q
from itertools import permutations, product
import json
import sys
import unittest

STAGES=("ingress","decode","publish")


@dataclass(frozen=True)
class Evidence:
    key: str
    stage: str
    tick: int
    outcome: str
    epoch: str = "paper-01"
    clock: str = "grid"


def summarize(plan, rows, cutoff):
    if type(cutoff) is not int or cutoff<0:
        raise ValueError("bad observation cutoff")
    if len(plan)!=len(dict(plan)) or any(type(k) is not str or not k or type(t) is not int or not 0<=t<=cutoff
                                        for k,t in plan):
        raise ValueError("bad cohort")
    origins=dict(plan)
    eligible={}
    excluded={"foreign":0,"after_cutoff":0,"duplicate":0}
    for r in rows:
        if r.stage not in STAGES or r.outcome not in ("ok","drop") or type(r.tick) is not int or r.tick<0:
            raise ValueError("invalid witness")
        if r.key not in origins or r.epoch!="paper-01" or r.clock!="grid":
            excluded["foreign"]+=1
            continue
        if r.tick>cutoff:
            excluded["after_cutoff"]+=1
            continue
        k=(r.key,r.stage)
        if k in eligible:
            if eligible[k]!=r:
                raise ValueError("conflicting same-stage evidence")
            excluded["duplicate"]+=1
        else:
            eligible[k]=r
    phases={stage:{"entered":0,"ok":0,"drop":0,"unknown":0,"ok_ticks":[]} for stage in STAGES}
    verdicts={}
    flags=[]
    for key,begin in plan:
        expected=None
        prev=begin
        for stage in STAGES:
            witness=eligible.get((key,stage))
            if expected is not None:
                if witness:
                    flags.append((key,stage,"witness_after_unresolved_or_drop"))
                continue
            bucket=phases[stage]
            bucket["entered"]+=1
            if witness is None or witness.tick<prev:
                bucket["unknown"]+=1
                expected="unknown:"+stage
                if witness is not None:
                    flags.append((key,stage,"backward_time"))
                continue
            bucket[witness.outcome]+=1
            if witness.outcome=="ok":
                bucket["ok_ticks"].append(witness.tick-prev)
                prev=witness.tick
            else:
                expected="drop:"+stage
        verdicts[key]=expected or "complete"
    total=len(plan)
    complete=sum(s=="complete" for s in verdicts.values())
    unknown=sum(s.startswith("unknown:") for s in verdicts.values())
    for a in phases.values():
        n=a["entered"]
        a["conditional_ok_bounds"]=[str(Q(a["ok"],n)),str(Q(a["ok"]+a["unknown"],n))] if n else None
        a["ok_ticks"].sort()
    return {"planned":total,"complete":complete,"unknown":unknown,
            "end_to_end_bounds":[str(Q(complete,total)),str(Q(complete+unknown,total))] if total else None,
            "by_stage":phases,"excluded":excluded,"flags":sorted(flags),"verdicts":verdicts}


PLAN=(("1",0),("2",0),("3",0),("4",0))
COMPLETE=[Evidence(k,s,t,"ok") for k,ts in (("1",(1,3,6)),("2",(2,4,7))) for s,t in zip(STAGES,ts)]
EARLY=COMPLETE+[Evidence(k,s,t,status) for k in ("3","4")
                for s,t,status in (("ingress",1,"ok"),("decode",5,"drop"))]
LATE=COMPLETE+[Evidence(k,s,t,status) for k in ("3","4")
               for s,t,status in (("ingress",1,"ok"),("decode",5,"ok"),("publish",8,"drop"))]


def report():
    ghost=[r for r in LATE if (r.key,r.stage)!=("4","decode")]
    return {
        "early":summarize(PLAN,EARLY,8),
        "late":summarize(PLAN,LATE,8),
        "missing_link":summarize(PLAN,ghost,8),
        "earlier_snapshot":summarize(PLAN,LATE,7),
        "noise":summarize(PLAN,LATE+[LATE[0],replace(LATE[1],epoch="old")],8),
    }


class Tests(unittest.TestCase):
    def test_fixed(self):
        r=report()
        self.assertEqual(r["early"]["end_to_end_bounds"],r["late"]["end_to_end_bounds"])
        self.assertEqual(r["late"]["end_to_end_bounds"],["1/2","1/2"])
        self.assertEqual(r["early"]["by_stage"]["decode"]["drop"],2)
        self.assertEqual(r["late"]["by_stage"]["publish"]["drop"],2)
        self.assertEqual(r["early"]["by_stage"]["publish"]["conditional_ok_bounds"],["1","1"])
        self.assertEqual(r["late"]["by_stage"]["publish"]["conditional_ok_bounds"],["1/2","1/2"])
        self.assertEqual(r["missing_link"]["end_to_end_bounds"],["1/2","3/4"])
        self.assertEqual(r["earlier_snapshot"]["end_to_end_bounds"],["1/2","1"])
        self.assertEqual(r["noise"]["excluded"],{"foreign":1,"after_cutoff":0,"duplicate":1})

    def test_stage_grid(self):
        vals=("", "ok", "drop")
        for state in product(vals, repeat=3):
            actual=summarize((("x",0),),
                [Evidence("x",s,j,o) for j,(s,o) in enumerate(zip(STAGES,state),1) if o],3)
            prefix=next((j for j in range(3) if state[j]!="ok"),3)
            self.assertEqual(actual["complete"],int(prefix==3))
            self.assertEqual(actual["unknown"],int(prefix<3 and state[prefix]==""))
            for idx,s in enumerate(STAGES):
                ph=actual["by_stage"][s]
                self.assertEqual(ph["entered"],int(idx<=prefix))
                self.assertEqual(ph["entered"],ph["ok"]+ph["drop"]+ph["unknown"])

    def test_partial_event_orders(self):
        keys=("1",)
        base=[r for r in LATE if r.key in keys]
        for order in permutations(base+[base[0],replace(base[-1],clock="other")]):
            self.assertEqual(summarize(PLAN,order,8),summarize(PLAN,base+[base[0],replace(base[-1],clock="other")],8))

    def test_conflicts_and_backwards(self):
        with self.assertRaises(ValueError):
            summarize(PLAN,LATE+[replace(LATE[0],outcome="drop")],8)
        with self.assertRaises(ValueError):
            summarize(PLAN,[replace(LATE[0],tick=True)],8)
        bad=[replace(r,tick=0) if (r.key,r.stage)==("1","decode") else r for r in LATE]
        self.assertIn(("1","decode","backward_time"),summarize(PLAN,bad,8)["flags"])


if __name__=="__main__":
    if sys.argv[1:]==["report"]:
        print(json.dumps(report(),sort_keys=True))
    else:
        unittest.main(verbosity=2)
