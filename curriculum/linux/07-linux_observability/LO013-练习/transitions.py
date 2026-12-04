"""Only offline fabricated scheduling events. Not a probe or kernel parser."""
import itertools
import json
import sys
from dataclasses import dataclass, replace

CTX=("fictional-scheduler","epoch-2","virtual-us","window-0-48")
WINDOW=(0,48)
TASKS={"alpha-1","beta-1","gamma-1"}
KINDS=("wake","new","run","out")
COVERAGES=("wake-only","formatted-zero-only","paper-reference")

class Reject(ValueError):
    pass

@dataclass(frozen=True)
class Event:
    context:tuple
    token:str
    task:str
    tick:int
    kind:str
    prev:str|None

def e(task,tick,kind,prev=None):
    return Event(CTX,f"{task}/{tick}/{kind}",task,tick,kind,prev)

ROWS=(
    e("alpha-1",1,"wake"), e("alpha-1",3,"run"),
    e("alpha-1",5,"out","preempt-format-nonzero"), e("alpha-1",23,"run"),
    e("alpha-1",24,"out","sleep"),
    e("beta-1",30,"new"), e("beta-1",37,"run"),
    e("beta-1",39,"out","sleep"),
    e("gamma-1",44,"run"),
)

def need(ok,why):
    if not ok:
        raise Reject(why)

def validate(rows):
    ids=set()
    positions=set()
    for r in rows:
        need(r.context==CTX,"context")
        need(r.task in TASKS,"task-generation")
        need(type(r.tick) is int and WINDOW[0]<=r.tick<WINDOW[1],"window-tick")
        need(r.kind in KINDS,"event-kind")
        need(type(r.token) is str and r.token and r.token not in ids,"event-id")
        ids.add(r.token)
        k=(r.task,r.tick)
        need(k not in positions,"same-task-tie-unresolved")
        positions.add(k)
        need((r.prev in ("runnable-format-zero","preempt-format-nonzero","sleep")) if r.kind=="out"
             else (r.prev is None),"state-provenance")
    return sorted(rows,key=lambda r:r.tick)

def included(r,mode):
    if r.kind=="wake":
        return True
    if r.kind=="new":
        return mode!="wake-only"
    if r.kind=="out":
        if mode=="wake-only":
            return False
        if r.prev=="runnable-format-zero":
            return True
        if mode=="paper-reference":
            return r.prev=="preempt-format-nonzero"
    return False

def analyze(rows,mode):
    need(mode in COVERAGES,"coverage-mode")
    seq=validate(tuple(rows))
    starts={}
    running=set()
    matches=[]
    missing=[]
    ignored=[]
    for r in seq:
        k=r.task
        if r.kind in ("wake","new"):
            need(k not in running and k not in starts,"duplicate-ready-boundary")
        if r.kind=="out":
            need(k in running,"switch-out-without-run")
            running.remove(k)
            if r.prev=="sleep":
                starts.pop(k,None)
        if included(r,mode):
            starts[k]=(r.tick,r.kind if r.kind!="out" else r.prev)
        elif r.kind in ("wake","new") or (r.kind=="out" and r.prev!="sleep"):
            ignored.append(r.token)
        if r.kind=="run":
            need(k not in running,"duplicate-switch-in")
            running.add(k)
            start=starts.pop(k,None)
            if start is None:
                missing.append({"task":k,"at":r.tick,"wait":None})
            else:
                matches.append({"task":k,"start":start[0],"cause":start[1],"at":r.tick,
                                "wait":r.tick-start[0]})
    return {"mode":mode,"window":WINDOW,"observed_switch_ins":len(matches)+len(missing),
            "pairs":matches,"unknown":missing,"coverage_excluded":ignored,
            "known_waits":[m["wait"] for m in matches],
            "right_open_starts":starts}

def grids():
    starts=0
    outcomes=0
    for mask in itertools.product((False,True),repeat=3):
        # Independent event design: each key runs precisely once; a removed start
        # does not create a zero and another key never supplies the start.
        fixture=[]
        desired=[]
        for i,k in enumerate(sorted(TASKS)):
            x=2+i*6
            if mask[i]:
                fixture.append(e(k,x,"wake"))
                desired.append(i+1)
            fixture.append(e(k,x+i+1,"run"))
        v=analyze(fixture,"paper-reference")
        need(v["known_waits"]==desired and len(v["unknown"])==mask.count(False),"matching-oracle")
        starts+=1
    for mode in COVERAGES:
        for k,prev in itertools.product(KINDS,("runnable-format-zero","preempt-format-nonzero","sleep")):
            r=e("alpha-1",5,k,prev if k=="out" else None)
            label=("new" if k=="new" else "wake" if k=="wake" else prev if k=="out" else "run")
            sets=({"wake"} if mode=="wake-only" else
                  {"wake","new","runnable-format-zero"} if mode=="formatted-zero-only" else
                  {"wake","new","runnable-format-zero","preempt-format-nonzero"})
            need(included(r,mode)==(label in sets),"coverage-oracle")
            outcomes+=1
    return {"missing_start_patterns":starts,"policy_event_shapes":outcomes}

def report():
    outcomes={k:analyze(ROWS,k) for k in COVERAGES}
    need([outcomes[k]["known_waits"] for k in COVERAGES]==[[2],[2,7],[2,18,7]],"fixed-waits")
    need([len(outcomes[k]["unknown"]) for k in COVERAGES]==[3,2,1],"unknown-count")
    need(outcomes["paper-reference"]==analyze(tuple(reversed(ROWS)),"paper-reference"),"read-order")
    open_case=analyze(ROWS+(e("alpha-1",46,"wake"),),"paper-reference")
    need(open_case["right_open_starts"]=={"alpha-1":(46,"wake")},"right-edge")
    def alter(i,**kv):
        return ROWS[:i]+(replace(ROWS[i],**kv),)+ROWS[i+1:]
    tests=(
        ("coverage-mode",lambda:analyze(ROWS,"other")),
        ("context",lambda:analyze(alter(0,context=("another",)),"paper-reference")),
        ("task-generation",lambda:analyze(alter(0,task="alpha-0"),"paper-reference")),
        ("window-tick",lambda:analyze(alter(0,tick=48),"paper-reference")),
        ("window-tick",lambda:analyze(alter(0,tick=True),"paper-reference")),
        ("event-kind",lambda:analyze(alter(0,kind="other"),"paper-reference")),
        ("event-id",lambda:analyze(alter(1,token=ROWS[0].token),"paper-reference")),
        ("same-task-tie-unresolved",lambda:analyze(alter(1,tick=1),"paper-reference")),
        ("state-provenance",lambda:analyze(alter(2,prev="nonzero"),"paper-reference")),
        ("state-provenance",lambda:analyze(alter(0,prev="sleep"),"paper-reference")),
        ("duplicate-ready-boundary",lambda:analyze(ROWS+(e("alpha-1",2,"wake"),),"paper-reference")),
        ("switch-out-without-run",lambda:analyze(ROWS+(e("beta-1",29,"out","sleep"),),"paper-reference")),
        ("duplicate-switch-in",lambda:analyze(ROWS+(e("alpha-1",4,"run"),),"paper-reference")),
    )
    rejected=[]
    for expected,fn in tests:
        try:
            fn()
        except Reject as err:
            need(str(err)==expected,"wrong-rejection")
            rejected.append(expected)
        else:
            raise Reject("negative-accepted")
    return {"schema":"lo013.transitions.v1","modes":outcomes,
            "right_edge":open_case,"negative_cases":rejected,"grids":grids()}

if __name__=="__main__":
    if sys.argv[1:]!=["--report"]:
        raise SystemExit("usage: transitions.py --report")
    print(json.dumps(report(),sort_keys=True,separators=(",",":")))
