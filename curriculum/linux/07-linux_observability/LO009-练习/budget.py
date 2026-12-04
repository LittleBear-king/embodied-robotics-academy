"""Finite in-memory observer overhead budget example; no actual measurement."""
import itertools
import json
import sys
from dataclasses import dataclass, replace
from fractions import Fraction as F

CTX=("paper-fixture-v1","generation-9","external-ruler","application-adopted")
LOADS=("calm","burst")
ORDERS=("AB","BA")
ARMS=("A","B")
PLAN=tuple(itertools.product(LOADS,ORDERS,ARMS))
SLOTS=tuple(range(8))
TICKS={"calm":(0,10,20,30,40,50,60,70),"burst":(0,1,2,3,40,41,42,43)}
DEADLINE,TAIL_BUDGET,CPU_BUDGET=20,2,10
LABELS=("full","lost","unknown","truncated","disabled")

class Reject(ValueError):
    pass

@dataclass(frozen=True)
class Run:
    context:tuple
    load:str
    order:str
    arm:str
    place:int
    effective:str
    fixture:tuple
    base_ok:bool
    endpoint_values:tuple
    work_cpu:int
    observer_rows:tuple

def need(a,why):
    if not a:
        raise Reject(why)

def make(load,order,arm):
    p=order.index(arm)
    d=(7,8,9,8,9,10,8,9) if load=="calm" else (9,10,11,11,10,11,12,12)
    shift=2*(p==0)+(arm=="B")
    return Run(CTX,load,order,arm,p,"off" if arm=="A" else "on",TICKS[load],True,
               tuple(x+shift for x in d),
               100+5*(load=="burst")+4*(p==0)+8*(arm=="B"),
               ("disabled" if arm=="A" else "full",)*8)

BASE=tuple(make(*p) for p in PLAN)

def percentile(values,p):
    return sorted(values)[(len(values)*p+99)//100-1]

def evaluate(R):
    ix={}
    for r in R:
        need(r.context==CTX,"context")
        key=(r.load,r.order,r.arm)
        need(key in PLAN,"planned-run")
        need(key not in ix,"duplicate-run")
        need(type(r.place) is int and r.place==r.order.index(r.arm),"position")
        need(r.effective==("off" if r.arm=="A" else "on"),"actual-observer")
        need(r.fixture==TICKS[r.load],"fixture")
        need(type(r.base_ok) is bool,"baseline-evidence")
        need(len(r.endpoint_values)==8 and all(type(v) is int and v>=0 for v in r.endpoint_values),
             "independent-ruler")
        need(type(r.work_cpu) is int and r.work_cpu>=0,"cpu-account")
        need(len(r.observer_rows)==8 and all(x in LABELS for x in r.observer_rows),"observer-ledger")
        need((set(r.observer_rows)=={"disabled"}) if r.arm=="A" else ("disabled" not in r.observer_rows),
             "record-state-scope")
        ix[key]=r
    need(set(ix)==set(PLAN),"run-coverage")
    failed,unknown=set(),set()
    results={}
    for load in LOADS:
        tail,cpu=[],[]
        pair_view={}
        for seq in ORDERS:
            A=ix[load,seq,"A"]
            B=ix[load,seq,"B"]
            if not (A.base_ok and B.base_ok):
                unknown.add("baseline-unproved")
                pair_view[seq]=None
                continue
            d=percentile(B.endpoint_values,95)-percentile(A.endpoint_values,95)
            c=B.work_cpu-A.work_cpu
            tail.append(d)
            cpu.append(c)
            counts={x:B.observer_rows.count(x) for x in LABELS[:-1]}
            if any(x>DEADLINE for x in B.endpoint_values):
                failed.add("user-deadline")
            if counts["lost"]:
                failed.add("observation-lost")
            if counts["truncated"]:
                failed.add("observation-truncated")
            if counts["unknown"]:
                unknown.add("observation-unproved")
            pair_view[seq]={"p95_A":percentile(A.endpoint_values,95),
                            "p95_B":percentile(B.endpoint_values,95),
                            "p95_gap":d,"cpu_gap":c,"counts_B":counts,
                            "p95_of_slot_gaps":percentile(tuple(b-a for a,b in
                                zip(A.endpoint_values,B.endpoint_values)),95)}
        t=F(sum(tail),2) if len(tail)==2 else None
        c=F(sum(cpu),2) if len(cpu)==2 else None
        if t is not None and t>TAIL_BUDGET:
            failed.add("tail-budget")
        if c is not None and c>CPU_BUDGET:
            failed.add("cpu-budget")
        results[load]={"pairs":pair_view,"balanced_tail_gap":None if t is None else str(t),
                       "balanced_cpu_gap":None if c is None else str(c)}
    return {"decision":"FAIL" if failed else ("UNKNOWN" if unknown else "PASS"),
            "failure":sorted(failed),"unknown":sorted(unknown),"strata":results}

def mutate(load,seq,arm,fn):
    return tuple(fn(r) if (r.load,r.order,r.arm)==(load,seq,arm) else r for r in BASE)

def scenario():
    tail=BASE
    for seq in ORDERS:
        tail=tuple(replace(r,endpoint_values=r.endpoint_values[:-1]+(r.endpoint_values[-1]+5,))
                   if (r.load,r.order,r.arm)==("burst",seq,"B") else r for r in tail)
    cpu=tuple(replace(r,work_cpu=r.work_cpu+7) if r.load=="calm" and r.arm=="B" else r for r in BASE)
    def obs(v):
        return mutate("burst","BA","B",lambda r:replace(r,observer_rows=(v,)+r.observer_rows[1:]))
    return {"healthy":evaluate(BASE),"rare_tail":evaluate(tail),"cpu":evaluate(cpu),
            "lost":evaluate(obs("lost")),"truncated":evaluate(obs("truncated")),
            "unknown_capture":evaluate(obs("unknown")),
            "failed_zero_reference":evaluate(mutate("calm","AB","B",lambda r:replace(r,base_ok=False)))}

def grids():
    block,rank=0,0
    for d,s,b in itertools.product(range(-2,5),range(5),range(5,11)):
        ab=(b+d)-(b+s)
        ba=(b+d+s)-b
        need(F(ab+ba,2)==d,"block-oracle")
        block+=1
    for case in itertools.product(range(4),repeat=4):
        for p in (25,50,75,95):
            ref=next(x for x in range(4) if sum(y<=x for y in case)*100>=p*len(case))
            need(ref==percentile(case,p),"rank-oracle")
            rank+=1
    return {"balanced_offsets":block,"rank_cases":rank}

def report():
    ss=scenario()
    need({k:v["decision"] for k,v in ss.items()}==
         {"healthy":"PASS","rare_tail":"FAIL","cpu":"FAIL","lost":"FAIL","truncated":"FAIL",
          "unknown_capture":"UNKNOWN","failed_zero_reference":"UNKNOWN"},"known-cases")
    need(ss["rare_tail"]["failure"]==["tail-budget"],"rare-tail-cause")
    need(ss["healthy"]==evaluate(tuple(reversed(BASE))),"read-order")
    def m(**kw):
        return (replace(BASE[0],**kw),)+BASE[1:]
    neg=(
        ("context",m(context=("another",))),
        ("planned-run",m(load="other")),
        ("duplicate-run",BASE+(BASE[0],)),
        ("position",m(place=1)),
        ("actual-observer",m(effective="on")),
        ("fixture",m(fixture=TICKS["burst"])),
        ("baseline-evidence",m(base_ok=1)),
        ("independent-ruler",m(endpoint_values=(None,)*8)),
        ("cpu-account",m(work_cpu=-1)),
        ("observer-ledger",m(observer_rows=("full",)*7)),
        ("record-state-scope",m(observer_rows=("full",)*8)),
        ("run-coverage",BASE[:-1]),
    )
    rejects=[]
    for why,data in neg:
        try:
            evaluate(data)
        except Reject as exc:
            need(str(exc)==why,"wrong-rejection")
            rejects.append(why)
        else:
            raise Reject("negative-accepted")
    return {"schema":"lo009.observer-budget.v1","cases":ss,"negative_cases":rejects,
            "grids":grids(),"budgets":{"deadline":DEADLINE,"tail_gap":TAIL_BUDGET,"cpu_gap":CPU_BUDGET}}

if __name__=="__main__":
    if sys.argv[1:]!=["--report"]:
        raise SystemExit("usage: budget.py --report")
    print(json.dumps(report(),sort_keys=True,separators=(",",":")))
