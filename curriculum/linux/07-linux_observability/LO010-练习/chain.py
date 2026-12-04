"""Synthetic chain evidence, bounded read intervals, no actual trace or device."""
import itertools
import json
import sys
from dataclasses import dataclass, replace
from fractions import Fraction as F

CTX=("paper-decode-chain","capture-12","virtual-reference","receiver-adopted")
PLAN={0:20,1:22,2:24,3:26}
WINDOW=(20,28)
CUT=44
DEADLINE=14
NAMES=("emit","queue","done","adopt","reject")
CHAIN=("emit","queue","done","adopt")
MODES=("zero-work","normal","observation-disabled")

class Rejected(ValueError):
    pass

@dataclass(frozen=True)
class Record:
    context:tuple
    opportunity:int
    token:str
    stage:str
    lo:int
    hi:int
    seen_at:int
    code:str|None=None

@dataclass(frozen=True)
class Capture:
    context:tuple
    mode:str
    cut:int
    baseline:str
    ruler:str
    quality:tuple
    rows:tuple

def entry(i,k,lo,hi=None,seen=None,code=None):
    hi=lo if hi is None else hi
    return Record(CTX,i,f"{i}:{k}",k,lo,hi,hi if seen is None else seen,code)

ROWS=(
    entry(0,"emit",20), entry(0,"queue",22),entry(0,"done",25),entry(0,"adopt",28,29),
    entry(1,"emit",22), entry(1,"done",32),entry(1,"adopt",35,36),
    entry(2,"emit",24), entry(2,"reject",26,27,code="no-credit"),
    entry(3,"emit",26), entry(3,"queue",29), entry(3,"done",35),
)
ACTIVE=Capture(CTX,"normal",CUT,"established","verified",("complete","loss","complete","unknown"),ROWS)
EMPTY=Capture(CTX,"zero-work",CUT,"established","verified",("complete",)*4,())
OFF=Capture(CTX,"observation-disabled",CUT,"established","verified",("disabled",)*4,())

def need(ok,why):
    if not ok:
        raise Rejected(why)

def bound(source,end):
    return end.lo-source.hi,end.hi-source.lo

def timeline_possible(records):
    current=None
    for r in records:
        current=r.lo if current is None else max(current,r.lo)
        if current>r.hi:
            return False
    return True

def status(xs):
    if xs[1]<=DEADLINE:
        return "timely"
    if xs[0]>DEADLINE:
        return "late"
    return "deadline-ambiguous"

def inspect(c):
    need(c.context==CTX,"capture-context")
    need(c.mode in MODES,"mode")
    need(type(c.cut) is int and c.cut>=WINDOW[1],"cut")
    need(c.baseline in ("established","unknown"),"baseline")
    need(c.ruler in ("verified","uncertain"),"ruler")
    need(len(c.quality)==4 and all(x in ("complete","loss","unknown","disabled") for x in c.quality),"quality")
    need((c.quality==("disabled",)*4) if c.mode=="observation-disabled" else
         ("disabled" not in c.quality),"mode-quality")
    scene=() if c.mode=="zero-work" else tuple(PLAN)
    if c.mode!="normal":
        need(not c.rows,"negative-control-rows")
    ix={i:{} for i in scene}
    identities=set()
    for r in c.rows:
        need(r.context==CTX,"record-context")
        need(type(r.opportunity) is int and r.opportunity in ix,"slot")
        need(r.stage in NAMES,"stage")
        need(type(r.token) is str and r.token and r.token not in identities,"record-id")
        identities.add(r.token)
        need(r.stage not in ix[r.opportunity],"stage-duplicate")
        need(all(type(x) is int for x in (r.lo,r.hi,r.seen_at)) and
             WINDOW[0]<=r.lo<=r.hi<=r.seen_at<c.cut,"event-window")
        need((r.code=="no-credit") if r.stage=="reject" else (r.code is None),"terminal-code")
        need(r.stage!="emit" or r.lo<=PLAN[r.opportunity]<=r.hi,"source-binding")
        ix[r.opportunity][r.stage]=r
    views={}
    for i,v in ix.items():
        source,end,block=(v.get(k) for k in ("emit","adopt","reject"))
        kinds=tuple(k for k in NAMES if k in v)
        need(not block or not any(k in v for k in ("queue","done","adopt")),"terminal-conflict")
        chron=[v[k] for k in (("emit","reject") if block else CHAIN) if k in v]
        need(timeline_possible(chron),"clock-conflict")
        gaps=[]
        if end:
            for j,k in enumerate(CHAIN[:-1]):
                if k not in v:
                    need(c.quality[j]!="complete","mandatory-marker-disagreement")
                    gaps.append(k)
        age=None
        if c.mode=="observation-disabled":
            label="unobserved"
        elif block:
            label="explicit-rejection"
        elif end:
            if source is None or c.ruler!="verified":
                label="adopted-time-unproved"
            else:
                age=bound(source,end)
                label="adopted-time-unproved" if age[0]<0 else status(age)
        else:
            label="terminal-unproved"
        views[i]={"status":label,"stages":kinds,"missing_mandatory_marker_on_adopted_path":gaps,
                  "age_bound":age}
    finds=sum(v["status"] in ("timely","late","deadline-ambiguous","adopted-time-unproved") for v in views.values())
    explicit=sum(v["status"]=="explicit-rejection" for v in views.values())
    return {"mode":c.mode,"decision":"replay-qualified-only" if c.baseline=="established" and
            c.ruler=="verified" and c.mode=="normal" else "no-integration-claim","scope":"synthetic-only",
            "cut":c.cut,"window":WINDOW,"baseline":c.baseline,"ruler":c.ruler,"quality":c.quality,
            "scheduled":len(scene),"seen_adopted":finds,"seen_explicit_rejection":explicit,
            "unproved_terminal":len(scene)-finds-explicit,"samples":views}

def change_index(idx,**kv):
    return replace(ACTIVE,rows=ROWS[:idx]+(replace(ROWS[idx],**kv),)+ROWS[idx+1:])

def grid():
    n=0
    opts=tuple(itertools.combinations_with_replacement(range(4),2))
    for a,b,c in itertools.product(opts,repeat=3):
        observations=(entry(0,"emit",*a),entry(0,"queue",*b),entry(0,"done",*c))
        expected=any(x<=y<=z for x,y,z in itertools.product(*(range(lo,hi+1) for lo,hi in (a,b,c))))
        need(timeline_possible(observations)==expected,"chronology-oracle")
        n+=1
    return n

def report():
    a=inspect(ACTIVE)
    n=inspect(EMPTY)
    o=inspect(OFF)
    extra=entry(3,"adopt",40,41,seen=47)
    later=inspect(replace(ACTIVE,cut=49,rows=ROWS+(extra,)))
    uncertain=inspect(replace(ACTIVE,ruler="uncertain"))
    need((a["seen_adopted"],a["seen_explicit_rejection"],a["unproved_terminal"])==(2,1,1),"initial-count")
    need(a["samples"][1]["missing_mandatory_marker_on_adopted_path"]==["queue"],"telemetry-gap")
    need(later["samples"][3]["status"]=="deadline-ambiguous","late-proof")
    need(uncertain["decision"]=="no-integration-claim","guard")
    need(a==inspect(replace(ACTIVE,rows=tuple(reversed(ROWS)))),"row-order")
    tests=(
        ("capture-context",replace(ACTIVE,context=("wrong",))),
        ("mode",replace(ACTIVE,mode="invalid")),
        ("cut",replace(ACTIVE,cut=27)),
        ("baseline",replace(ACTIVE,baseline="magic")),
        ("ruler",replace(ACTIVE,ruler="other")),
        ("quality",replace(ACTIVE,quality=("complete",))),
        ("mode-quality",replace(OFF,quality=("complete",)*4)),
        ("negative-control-rows",replace(EMPTY,rows=ROWS)),
        ("record-context",change_index(0,context=("stale",))),
        ("slot",change_index(0,opportunity=True)),
        ("stage",change_index(0,stage="lost")),
        ("record-id",change_index(1,token=ROWS[0].token)),
        ("stage-duplicate",replace(ACTIVE,rows=ROWS+(replace(ROWS[1],token="new"),))),
        ("event-window",replace(ACTIVE,rows=ROWS+(extra,))),
        ("terminal-code",change_index(8,code=None)),
        ("source-binding",change_index(0,lo=21,hi=21,seen_at=21)),
        ("terminal-conflict",replace(ACTIVE,rows=ROWS+(entry(2,"adopt",34),))),
        ("clock-conflict",change_index(3,lo=21,hi=21,seen_at=21)),
        ("mandatory-marker-disagreement",replace(ACTIVE,quality=("complete",)*4)),
    )
    negative=[]
    for reason,scenario in tests:
        try:
            inspect(scenario)
        except Rejected as e:
            need(str(e)==reason,"negative-wrong-reason")
            negative.append(reason)
        else:
            raise Rejected("negative-passed")
    return {"schema":"lo010.chain.v1","initial":a,"zero_work":n,"off":o,"later":later,
            "uncertain_clock":uncertain,"negative_cases":negative,"chronology_grids":grid()}

if __name__=="__main__":
    if sys.argv[1:]!=["--report"]:
        raise SystemExit("usage: chain.py --report")
    print(json.dumps(report(),sort_keys=True,separators=(",",":")))
