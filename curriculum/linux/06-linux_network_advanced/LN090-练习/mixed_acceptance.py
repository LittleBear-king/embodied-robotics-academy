"""Deterministic work-slot ledger for mixed load; no networking or files."""
from dataclasses import dataclass, replace
from fractions import Fraction as Q
from itertools import product
import json
import sys
import unittest


@dataclass(frozen=True)
class Job:
    key: str
    role: str
    arrival: int
    cost: int
    deadline: int


def validate(plan, closed, mode):
    keys=set()
    if mode not in ("fifo","interactive_first") or any(type(t) is not int or t < 0 for t in closed):
        raise ValueError("invalid mode or service window")
    for j in plan:
        if (type(j.key) is not str or not j.key or j.key in keys or j.role not in ("A","B") or
            any(type(v) is not int for v in (j.arrival,j.cost,j.deadline)) or
            j.arrival < 0 or j.cost < 1 or j.deadline < j.arrival):
            raise ValueError("invalid plan")
        keys.add(j.key)


def schedule(plan, closed=(), mode="fifo"):
    validate(plan, closed, mode)
    t=0
    pending=list(plan)
    events={}
    while pending:
        t=max(t,min(j.arrival for j in pending))
        while t in closed:
            t+=1
        j=min((j for j in pending if j.arrival <= t),
              key=lambda j:(mode=="interactive_first" and j.role=="B",j.arrival,j.key))
        pending.remove(j)
        start=t
        for _ in range(j.cost):
            while t in closed:
                t+=1
            t+=1
        events[j.key]=(start,t)
    return events


def tick_reference(plan, closed, mode):
    todo={j.key:j for j in plan}
    out={}
    running=None
    for t in range(max((j.arrival for j in plan),default=0)+sum(j.cost for j in plan)+len(closed)+1):
        if t in closed:
            continue
        if running is None:
            ready=sorted((j for j in todo.values() if j.arrival<=t), key=lambda j:(j.arrival,j.key))
            if not ready:
                continue
            a_ready=[j for j in ready if j.role=="A"]
            j=(a_ready or ready)[0] if mode=="interactive_first" else ready[0]
            del todo[j.key]
            running=j
            begin=t
            done=0
        done+=1
        if done==running.cost:
            out[running.key]=(begin,t+1)
            running=None
    if todo or running is not None:
        raise AssertionError("reference horizon insufficient")
    return out


def p95(values):
    xs=sorted(values)
    return xs[(95*len(xs)+99)//100-1] if xs else None


def assess(plan, witness):
    validate(plan, (), "fifo")
    keyed={j.key:j for j in plan}
    if set(witness)-set(keyed):
        raise ValueError("witness not in plan")
    for key,(start,end) in witness.items():
        j=keyed[key]
        if (type(start) is not int or type(end) is not int or start < j.arrival or end-start < j.cost):
            raise ValueError("invalid witness")
    spans=sorted(witness.values())
    if any(left[1] > right[0] for left,right in zip(spans,spans[1:])):
        raise ValueError("overlapping single-worker evidence")
    roles={}
    checks=[]
    for role,min_cover in (("A",Q(1)),("B",Q(1,2))):
        js=[j for j in plan if j.role==role]
        known=[j for j in js if j.key in witness]
        good=sum(witness[j.key][1]<=j.deadline for j in known)
        missing=len(js)-len(known)
        ci=[Q(good,len(js)),Q(good+missing,len(js))] if js else None
        status=("UNKNOWN" if ci is None else "FAIL" if ci[1] < min_cover
                else "PASS" if ci[0] >= min_cover else "UNKNOWN")
        checks.append(status)
        w=p95(witness[j.key][0]-j.arrival for j in known)
        r=p95(witness[j.key][1]-j.arrival for j in known)
        roles[role]={"n":len(js),"on_time":good,"late":len(known)-good,"unknown":missing,
                     "coverage_bounds":[str(x) for x in ci] if ci is not None else None,
                     "coverage_check":status,"p95_wait_observed":w,"p95_response_observed":r,
                     "busy_known":sum(j.cost for j in known)}
        if role=="A":
            # Threshold maximum on this finite class (not a population quantile).
            # One observed violation conclusively defeats it, even with missing evidence.
            tail_status="FAIL" if w is not None and max(witness[j.key][0]-j.arrival for j in known)>1 else (
                "PASS" if known and not missing else "UNKNOWN")
            checks.append(tail_status)
    completion="PASS" if plan and len(witness)==len(plan) else "UNKNOWN"
    checks.append(completion)
    verdict="FAIL" if "FAIL" in checks else "UNKNOWN" if "UNKNOWN" in checks else "PASS"
    return {"roles":roles,"A_wait_max_le_1":tail_status,"trace_complete":completion,"verdict":verdict}


WARM=(Job("01","A",0,1,2),Job("02","B",1,2,6),Job("03","A",3,1,5),Job("04","B",4,1,8))
BURST=(Job("01","B",0,3,5),Job("02","A",0,1,1),Job("03","A",0,1,2),Job("04","B",1,1,7))
LEFT=(Job("01","B",0,3,5),Job("02","A",1,1,2),Job("03","A",3,1,5),Job("04","B",4,1,8))
BACKGROUND=tuple(replace(j,deadline=3) if j.role=="B" else j for j in BURST)


def cases():
    hold=schedule(BURST,mode="interactive_first")
    del hold["03"]
    return {
        "warm_fifo":assess(WARM,schedule(WARM)),
        "warm_priority":assess(WARM,schedule(WARM,mode="interactive_first")),
        "burst_fifo":assess(BURST,schedule(BURST)),
        "burst_priority":assess(BURST,schedule(BURST,mode="interactive_first")),
        "burst_pause":assess(BURST,schedule(BURST,closed=(0,),mode="interactive_first")),
        "burst_missing":assess(BURST,hold),
        "nonpreemptive_prefix":assess(LEFT,schedule(LEFT,mode="interactive_first")),
        "background_deadlines":assess(BACKGROUND,schedule(BACKGROUND,mode="interactive_first")),
    }


class Tests(unittest.TestCase):
    def test_fixed_cases(self):
        s=cases()
        self.assertEqual({k:v["verdict"] for k,v in s.items()},
            {"warm_fifo":"PASS","warm_priority":"PASS","burst_fifo":"FAIL","burst_priority":"PASS",
             "burst_pause":"FAIL","burst_missing":"UNKNOWN","nonpreemptive_prefix":"FAIL","background_deadlines":"FAIL"})
        a,b=s["burst_fifo"],s["burst_priority"]
        self.assertEqual([a["roles"][g]["busy_known"] for g in ("A","B")],[2,4])
        self.assertEqual([b["roles"][g]["busy_known"] for g in ("A","B")],[2,4])
        self.assertEqual([a["roles"]["A"]["p95_response_observed"],b["roles"]["A"]["p95_response_observed"]],[5,2])
        self.assertEqual([a["roles"]["B"]["p95_response_observed"],b["roles"]["B"]["p95_response_observed"]],[5,5])
        self.assertEqual(s["burst_missing"]["roles"]["A"]["coverage_bounds"],["1/2","1"])

    def test_paired_tick_oracle(self):
        opts=tuple(product(("A","B"),range(2),range(1,3)))
        for data,mode,closed in product(product(opts,repeat=3),("fifo","interactive_first"),((),(0,),(1,3))):
            plan=tuple(Job(str(i),role,a,c,9) for i,(role,a,c) in enumerate(data))
            ref=tick_reference(plan,closed,mode)
            self.assertEqual(schedule(plan,closed,mode),ref)
            self.assertEqual(schedule(plan[::-1],closed,mode),ref)

    def test_coverage_classification_all_completions(self):
        for mask in product((False,True),repeat=4):
            for plan, mode in product((BURST,BACKGROUND),("fifo","interactive_first")):
                full=schedule(plan,mode=mode)
                filtered={j.key:full[j.key] for j,keep in zip(plan,mask) if keep}
                actual=assess(plan,filtered)
                for g,min_cover in (("A",Q(1)),("B",Q(1,2))):
                    selected=[j for j in plan if j.role==g]
                    known=[j for j in selected if j.key in filtered]
                    low=sum(filtered[j.key][1]<=j.deadline for j in known)
                    v=[Q(low+sum(fill),len(selected))>=min_cover
                       for fill in product((0,1),repeat=len(selected)-len(known))]
                    ref="PASS" if all(v) else "UNKNOWN" if any(v) else "FAIL"
                    self.assertEqual(actual["roles"][g]["coverage_check"],ref)

    def test_mutations_and_evidence_precedence(self):
        base=schedule(BURST)
        self.assertEqual(assess(BURST,{"02":base["02"]})["verdict"],"FAIL")
        self.assertEqual(assess(BURST,{})["verdict"],"UNKNOWN")
        for plan,witness in ((BURST+BURST,{}),(BURST,{"different":(0,1)}),
          (BURST,{"02":(1,1)}),(BURST,{"01":(0,3),"02":(0,1)}),(BURST,{"04":(0,1)})):
            with self.assertRaises(ValueError):
                 assess(plan,witness)


if __name__ == "__main__":
    if sys.argv[1:] == ["report"]:
        print(json.dumps(cases(),sort_keys=True))
    else:
        unittest.main(verbosity=2)
