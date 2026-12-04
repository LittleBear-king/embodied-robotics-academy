"""Synthetic process accounting pair. All counters live in these Python objects."""
import itertools
import json
import sys
from dataclasses import dataclass, replace
from fractions import Fraction as F

SCOPE=("toy-host","boot-9","synthetic-view","thread-group","evt-ref-alpha","reference-ms")
FIELDS=("utime","stime","guest_time","cutime","cstime")

class Reject(ValueError):
    pass

@dataclass(frozen=True)
class Reading:
    identity:tuple
    begin:int
    end:int
    hz:int
    counts:tuple|None
    proof:str

EARLY=Reading(SCOPE,1000,1002,100,(100,20,10,5,1),"identity-verified")
LATE=Reading(SCOPE,1198,1200,100,(130,26,14,40,8),"identity-verified")

def must(yes,why):
    if not yes:
        raise Reject(why)

def read(r):
    must(type(r.identity) is tuple and len(r.identity)==6 and
         all(type(v) is str and v for v in r.identity),"identity-shape")
    must(type(r.begin) is int and type(r.end) is int and
         0<=r.begin<=r.end,"clock-bracket")
    must(type(r.hz) is int and r.hz>0,"tick-rate")
    must(r.proof in ("identity-verified","identity-unproved"),"identity-proof")
    if r.counts is not None:
        must(type(r.counts) is tuple and len(r.counts)==5,"counter-shape")
        must(all(type(x) is int and x>=0 for x in r.counts),"counter-domain")
        must(r.counts[2]<=r.counts[0],"guest-subset")

def fraction_pair(low,high):
    return [str(low),str(high)]

def compare(a,b):
    read(a)
    read(b)
    decision=None
    if a.identity!=b.identity:
        decision="identity-or-scope-mismatch"
    elif a.proof!="identity-verified" or b.proof!="identity-verified":
        decision="identity-missing"
    elif a.hz!=b.hz:
        decision="tick-rate-mismatch"
    elif a.counts is None or b.counts is None:
        decision="missing-counter-view"
    elif b.begin<=a.end:
        decision="duration-not-strictly-positive-by-bound"
    else:
        d=tuple(y-x for x,y in zip(a.counts,b.counts))
        if any(x<0 for x in d):
            decision="counter-regression"
        elif d[2]>d[0]:
            decision="guest-split-inconsistent"
    if decision:
        return {"decision":decision,"accounting_ticks":None,"own_seconds":None,
                "elapsed_seconds":None,"core_equivalents":None}
    du,ds,dg,dcu,dcs=d
    wall=(F(b.begin-a.end,1000),F(b.end-a.begin,1000))
    own=F(du+ds,a.hz)
    utilization=(own/wall[1],own/wall[0])
    return {
        "decision":"comparable-synthetic",
        "accounting_ticks":{"own_user_incl_guest":du,"own_system":ds,"own_guest_subset":dg,
                            "own_user_without_guest":du-dg,"child_user_separate":dcu,
                            "child_system_separate":dcs},
        "own_seconds":str(own),"elapsed_seconds":fraction_pair(*wall),
        "core_equivalents":fraction_pair(*utilization),
        "user_fraction_of_own_cpu":None if du+ds==0 else str(F(du,du+ds)),
        "wait_or_latency_inferred":False,
    }

def scenarios():
    return {
        "ordinary":compare(EARLY,LATE),
        "same_total_other_composition":compare(EARLY,replace(LATE,counts=(110,46,12,40,8))),
        "known_zero":compare(EARLY,replace(LATE,counts=EARLY.counts)),
        "missing":compare(EARLY,replace(LATE,counts=None)),
        "changed_identity":compare(EARLY,replace(LATE,identity=SCOPE[:4]+("new",)+SCOPE[5:])),
        "unproved_scope":compare(EARLY,replace(LATE,proof="identity-unproved")),
        "hz_changed":compare(EARLY,replace(LATE,hz=250)),
        "overlap":compare(EARLY,replace(LATE,begin=1001)),
        "counter_regression":compare(EARLY,replace(LATE,counts=(90,26,14,40,8))),
        "guest_delta_inconsistent":compare(EARLY,replace(LATE,counts=(101,26,14,40,8))),
    }

def grids():
    interval_grid=0
    rate_grid=0
    brackets=tuple(itertools.combinations_with_replacement(range(5),2))
    for (a0,a1),(b0,b1) in itertools.product(brackets,repeat=2):
        if b0<=a1:
            continue
        steps=[y-x for x in range(a0,a1+1) for y in range(b0,b1+1)]
        must((min(steps),max(steps))==(b0-a1,b1-a0),"wall-oracle")
        for ticks,hz in itertools.product(range(5),(2,4,10)):
            r=F(ticks,hz)
            v=[r/F(t,1000) for t in steps]
            must((min(v),max(v))==(r/F(b1-a0,1000),r/F(b0-a1,1000)),"rate-oracle")
            rate_grid+=1
        interval_grid+=1
    return {"elapsed_grids":interval_grid,"rational_rate_grids":rate_grid}

def report():
    s=scenarios()
    a,b=s["ordinary"],s["same_total_other_composition"]
    must(a["own_seconds"]==b["own_seconds"]=="9/25","nominal-cpu")
    must(a["core_equivalents"]==["9/5","90/49"],"wall-normalization")
    must(a["accounting_ticks"]["own_user_without_guest"]==26 and
         a["accounting_ticks"]["child_user_separate"]==35,"component-separation")
    must(s["known_zero"]["own_seconds"]=="0" and s["known_zero"]["user_fraction_of_own_cpu"] is None and
         s["missing"]["own_seconds"] is None,"unobserved-vs-zero")
    tests=(
        ("identity-shape",replace(LATE,identity=SCOPE[:-1])),
        ("identity-shape",replace(LATE,identity=SCOPE[:-1]+("",))),
        ("clock-bracket",replace(LATE,begin=1201)),
        ("clock-bracket",replace(LATE,begin=True)),
        ("tick-rate",replace(LATE,hz=0)),
        ("tick-rate",replace(LATE,hz=True)),
        ("identity-proof",replace(LATE,proof="guess")),
        ("counter-shape",replace(LATE,counts=(1,2))),
        ("counter-domain",replace(LATE,counts=(130,26,14,40,-8))),
        ("counter-domain",replace(LATE,counts=(130,True,14,40,8))),
        ("guest-subset",replace(LATE,counts=(130,26,140,40,8))),
    )
    negatives=[]
    for why,test in tests:
        try:
            compare(EARLY,test)
        except Reject as e:
            must(str(e)==why,"wrong-rejection")
            negatives.append(why)
        else:
            raise Reject("negative-accepted")
    return {"schema":"lo012.accounting.v1","cases":s,"negative_cases":negatives,"grids":grids()}

if __name__=="__main__":
    if sys.argv[1:]!=["--report"]:
        raise SystemExit("usage: accounting.py --report")
    print(json.dumps(report(),sort_keys=True,separators=(",",":")))
