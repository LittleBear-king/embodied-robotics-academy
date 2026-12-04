"""Finite metric label accounting using invented, in-memory records only."""
import itertools
import json
import sys
from collections import Counter
from dataclasses import dataclass, replace

DEVICES=("A","B","C","D")
REGION={"A":"east","B":"east","C":"west","D":"west"}
WINDOWS=(0,1,2)
SCOPED=("region","instance","operation","outcome")
LABELS=SCOPED+("release","request")
FULL=SCOPED+("release",)
REQUEST=FULL+("request",)
CONTEXT=("toy-controller","generation-3","adopted-event","virtual-clock-v1")
POLICY_LIMITS=(8,10)
METRIC="work_events_total"
PATTERNS=(("poll","ok"),("poll","ok"),("send","flag"))
EXPECTED=tuple(itertools.product(WINDOWS,DEVICES,range(len(PATTERNS))))

class Rejected(ValueError):
    pass

@dataclass(frozen=True)
class Record:
    context:tuple
    window:int
    instance:str
    index:int
    region:str
    operation:str
    outcome:str
    release:str
    request:str

def need(ok,why):
    if not ok:
        raise Rejected(why)

def release(w,i):
    return "r2" if (i=="A" and w>=1) or (i=="B" and w>=2) else "r1"

def fixture():
    return tuple(Record(CONTEXT,w,i,x,REGION[i],*PATTERNS[x],release(w,i),f"{w}-{i}-{x}")
                 for w,i,x in EXPECTED)

FIXTURE=fixture()

def validate(rows,mode):
    need(mode in ("active","zero-work","observers-off"),"mode")
    seen,requests=set(),set()
    for r in rows:
        need(r.context==CONTEXT,"context")
        need(type(r.window) is int and r.window in WINDOWS,"window")
        need(r.instance in DEVICES and r.region==REGION[r.instance],"topology")
        need(type(r.index) is int and 0<=r.index<len(PATTERNS),"index")
        ident=(r.window,r.instance,r.index)
        need(ident not in seen,"duplicate-opportunity")
        seen.add(ident)
        need((r.operation,r.outcome)==PATTERNS[r.index],"synthetic-contract")
        need(r.release==release(r.window,r.instance),"release-identity")
        need(type(r.request) is str and r.request and r.request not in requests,"request-identity")
        requests.add(r.request)
    need(seen==(set(EXPECTED) if mode=="active" else set()),"opportunity-coverage")
    return rows

def key(row,fields):
    return (METRIC,)+tuple((p,getattr(row,p)) for p in fields)

def analyze(rows,fields,mode="active"):
    need(len(fields)==len(set(fields)) and set(fields)<=set(LABELS),"label-schema")
    need(tuple(x for x in LABELS if x in fields)==fields,"canonical-label-order")
    rows=validate(tuple(rows),mode)
    slices=[Counter(key(r,fields) for r in rows if r.window==w) for w in WINDOWS]
    union=set().union(*(set(x) for x in slices))
    active=[len(x) for x in slices]
    changed=[]
    prev=set()
    for s in slices:
        cur=set(s)
        changed.append({"new_vs_previous":len(cur-prev),"absent_vs_previous":len(prev-cur)})
        prev=cur
    least_view=[sum(key(row,fields) in s for row in rows if row.window==w)
                for w,s in enumerate(slices)]
    need(least_view==[sum(s.values()) for s in slices],"conservation")
    return {"mode":mode,"fields":fields,"active_by_window":active,"distinct_over_windows":len(union),
            "adjacent_changes":changed,"event_counts":[sum(s.values()) for s in slices],
            "known_recorded_events":len(rows),
            "zero_interpretation":"no-planned-work" if mode=="zero-work" else (
                "unobserved" if mode=="observers-off" else "observed"),
            "budget_ok":max(active,default=0)<=POLICY_LIMITS[0] and len(union)<=POLICY_LIMITS[1]
                if mode=="active" else None}

def projection(rows,fields):
    need(len(fields)==len(set(fields)) and set(fields)<=set(LABELS),"projection")
    return Counter(tuple(getattr(x,f) for f in fields) for x in rows)

def lump(counts,src_fields,dst_fields):
    ix=[src_fields.index(f) for f in dst_fields]
    out=Counter()
    for k,v in counts.items():
        out[tuple(k[i] for i in ix)]+=v
    return out

def overflow(rows,cap):
    counts=projection(rows,SCOPED)
    prioritized=sorted(counts)
    head=[k for k in prioritized[:cap]]
    tail=prioritized[cap:]
    head_rows=sum(counts[k] for k in head)
    tail_rows=sum(counts[k] for k in tail)
    need(head_rows+tail_rows==len(rows),"overflow-total")
    return {"named_series":len(head),"overflow_series":int(bool(tail)),
            "head_events":head_rows,"overflow_events":tail_rows,
            "lost_individual_tuple_breakdown":bool(tail),
            "scope":"toy-no-sdk-emulation"}

def grids():
    checks=0
    data=tuple(itertools.product(("E","W"),("ok","flag"),("p","s")))
    for chosen in itertools.product((False,True),repeat=len(data)):
        bag=[t for t,on in zip(data,chosen) if on]
        fine=Counter(bag)
        for size in range(4):
            for pick in itertools.combinations(range(3),size):
                direct=Counter(tuple(t[i] for i in pick) for t in bag)
                want=lump(fine,tuple(range(3)),pick)
                need(direct==want and sum(direct.values())==len(bag),"projection-oracle")
                need(len(direct)<=len(fine),"projection-cardinality")
                checks+=1
    return checks

def report():
    views={k:analyze(FIXTURE,f) for k,f in
           (("bounded",SCOPED),("release",FULL),("request",REQUEST))}
    baseline=analyze((),SCOPED,"zero-work")
    disabled=analyze((),SCOPED,"observers-off")
    kept=projection(FIXTURE,FULL)
    aggregate=lump(kept,FULL,("region","operation","outcome"))
    need(aggregate==projection(FIXTURE,("region","operation","outcome")),"aggregation")
    need(views["bounded"]["distinct_over_windows"]==8 and views["bounded"]["budget_ok"],"bounded")
    need(views["release"]["distinct_over_windows"]==12 and not views["release"]["budget_ok"],"churn")
    need(views["request"]["distinct_over_windows"]==36,"request-union")
    need(views["bounded"]==analyze(reversed(FIXTURE),SCOPED),"row-order")
    def edit(**kv):
        return (replace(FIXTURE[0],**kv),)+FIXTURE[1:]
    negatives=(
        ("mode",lambda:analyze(FIXTURE,SCOPED,"invalid")),
        ("label-schema",lambda:analyze(FIXTURE,SCOPED+("region",))),
        ("label-schema",lambda:analyze(FIXTURE,SCOPED+("external",))),
        ("canonical-label-order",lambda:analyze(FIXTURE,tuple(reversed(SCOPED)))),
        ("context",lambda:analyze(edit(context=("other",)),SCOPED)),
        ("window",lambda:analyze(edit(window=True),SCOPED)),
        ("topology",lambda:analyze(edit(region="west"),SCOPED)),
        ("topology",lambda:analyze(edit(instance="rogue"),SCOPED)),
        ("index",lambda:analyze(edit(index=5),SCOPED)),
        ("duplicate-opportunity",lambda:analyze(FIXTURE+(FIXTURE[0],),SCOPED)),
        ("synthetic-contract",lambda:analyze(edit(operation="send"),SCOPED)),
        ("release-identity",lambda:analyze(edit(release="r2"),SCOPED)),
        ("request-identity",lambda:analyze(edit(request=FIXTURE[1].request),SCOPED)),
        ("opportunity-coverage",lambda:analyze(FIXTURE[:-1],SCOPED)),
        ("opportunity-coverage",lambda:analyze(FIXTURE,SCOPED,"zero-work")),
        ("opportunity-coverage",lambda:analyze(FIXTURE,SCOPED,"observers-off")),
    )
    fails=[]
    for reason,f in negatives:
        try:
            f()
        except Rejected as e:
            need(str(e)==reason,"wrong-rejection")
            fails.append(reason)
        else:
            raise Rejected("negative-accepted")
    return {"schema":"lo008.metric-cardinality.v1","budget_active_union":POLICY_LIMITS,
            "views":views,"zero_work":baseline,"off":disabled,
            "collapsed_region_operation_outcome":[[k,v] for k,v in sorted(aggregate.items())],
            "example_overflow":overflow(tuple(r for r in FIXTURE if r.window==0),5),
            "negative_cases":fails,"projection_oracles":grids()}

if __name__=="__main__":
    if sys.argv[1:]!=["--report"]:
        raise SystemExit("usage: cardinality.py --report")
    print(json.dumps(report(),sort_keys=True,separators=(",",":")))
