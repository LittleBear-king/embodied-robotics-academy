"""LO003: discrete state-sampling reasoning using in-memory integers only."""
import itertools
import json
import sys
from dataclasses import dataclass, replace

CONTEXT=("toy-observer","generation-4","virtual-ticks","non-sticky-busy")
START, STOP, WIDTH = 0,12,3
PLAN=(1,4,7,10)
STARTS=tuple(range(START,STOP-WIDTH+1))
STATES=("zero","one","missing")

class Refused(ValueError):
    pass

@dataclass(frozen=True)
class Sample:
    slot:int
    target:int
    context:tuple
    lo:int|None
    hi:int|None
    value:str

def sample(i,lo,hi,tag="zero"):
    return Sample(i,PLAN[i],CONTEXT,lo,hi,tag)

EXACT_PLAN=tuple(sample(i,t,t) for i,t in enumerate(PLAN))
OBS=(sample(0,1,1),sample(1,4,5),sample(2,8,8),sample(3,None,None,"missing"))
OBS_EXACT=tuple(replace(s,lo=5) if s.slot==1 else s for s in OBS)
HIT=tuple(replace(s,value="one") if s.slot==1 else s for s in OBS)

def require(condition,why):
    if not condition:
        raise Refused(why)

def window_rows(rows):
    d={}
    for s in rows:
        require(s.context==CONTEXT,"context")
        require(type(s.slot) is int and 0<=s.slot<len(PLAN),"slot")
        require(s.slot not in d,"slot-duplicate")
        require(type(s.target) is int and s.target==PLAN[s.slot],"target")
        require(s.value in STATES,"signal-value")
        if s.value=="missing":
            require(s.lo is None and s.hi is None,"missing-bounds")
        else:
            require(type(s.lo) is int and type(s.hi) is int,"point-type")
            require(START<=s.lo<=s.hi<STOP,"point-bound")
            require(s.lo>=s.target,"pre-target")
        d[s.slot]=s
    require(set(d)==set(range(len(PLAN))),"missing-opportunity")
    observed=[d[i] for i in sorted(d) if d[i].value!="missing"]
    require(all(a.hi<b.lo for a,b in zip(observed,observed[1:])),"order-not-disjoint")
    return observed

def relation(start,width,lo,hi):
    if start<=lo and hi<start+width:
        return "certain-hit"
    if hi<start or lo>=start+width:
        return "certain-miss"
    return "maybe-hit"

def fit(rows,width=WIDTH):
    require(type(width) is int and 1<=width<=STOP-START,"width")
    observed=window_rows(rows)
    results={}
    for start in range(START,STOP-width+1):
        relations=[relation(start,width,s.lo,s.hi) for s in observed]
        yes=any(r=="certain-hit" for r in relations)
        maybe=any(r!="certain-miss" for r in relations)
        contradiction=any((s.value=="zero" and r=="certain-hit") or
                          (s.value=="one" and r=="certain-miss")
                          for s,r in zip(observed,relations))
        results[start]=(yes,maybe,not contradiction)
    return {
        "window":[START,STOP],"width":width,"nominal_points":list(PLAN),
        "planned_count":len(PLAN),"observed_count":len(observed),
        "certainly_detectable_starts":[k for k,(y,_,_) in results.items() if y],
        "possibly_detectable_starts":[k for k,(_,m,_) in results.items() if m],
        "undetectable_starts":[k for k,(_,m,_) in results.items() if not m],
        "consistent_single_pulse_starts":[k for k,(_,_,f) in results.items() if f],
        "no_pulse_consistent":all(r.value=="zero" for r in observed),
        "observed_brackets":[[s.slot,s.lo,s.hi,s.value] for s in observed],
    }

def exhaustive():
    scales=0
    for lo,hi,start,width in itertools.product(range(STOP),range(STOP),range(STOP),range(1,STOP+1)):
        if lo>hi or start+width>STOP:
            continue
        states={start<=t<start+width for t in range(lo,hi+1)}
        theory="maybe-hit" if len(states)==2 else ("certain-hit" if True in states else "certain-miss")
        require(theory==relation(start,width,lo,hi),"interval-oracle")
        scales+=1
    hidden=0
    for mask in itertools.product(STATES,repeat=4):
        rows=tuple(sample(i,None,None,"missing") if tag=="missing" else
                   replace(EXACT_PLAN[i],value=tag) for i,tag in enumerate(mask))
        value=fit(rows)
        expect=[s for s in STARTS if all(tag=="missing" or
                (s<=t<s+WIDTH)==(tag=="one") for tag,t in zip(mask,PLAN))]
        require(value["consistent_single_pulse_starts"]==expect,"pattern-oracle")
        hidden+=1
    return {"interval_relations":scales,"planned_read_patterns":hidden}

def report():
    plan,exact,bracket,positive=map(fit,(EXACT_PLAN,OBS_EXACT,OBS,HIT))
    require(plan["consistent_single_pulse_starts"]==[],"nominal-cover")
    require(exact["consistent_single_pulse_starts"]==[2,9],"actual-exact")
    require(bracket["consistent_single_pulse_starts"]==[2,5,9],"acquisition-bracket")
    require(bracket["undetectable_starts"]==[9],"blind-starts")
    require(positive["consistent_single_pulse_starts"]==[2,3,4,5],"positive-candidate")
    require(bracket==fit(tuple(reversed(OBS))),"report-order")
    require(bracket["no_pulse_consistent"] and not positive["no_pulse_consistent"],"no-pulse-model")
    test=(
        ("context",(replace(OBS[0],context=("other",)),)+OBS[1:],WIDTH),
        ("slot",(replace(OBS[0],slot=True),)+OBS[1:],WIDTH),
        ("slot-duplicate",OBS+(OBS[0],),WIDTH),
        ("target",(replace(OBS[0],target=2),)+OBS[1:],WIDTH),
        ("signal-value",(replace(OBS[0],value="maybe"),)+OBS[1:],WIDTH),
        ("missing-bounds",OBS[:-1]+(replace(OBS[3],lo=10,hi=10),),WIDTH),
        ("point-type",(replace(OBS[0],lo=True),)+OBS[1:],WIDTH),
        ("point-bound",OBS[:-1]+(sample(3,12,12),),WIDTH),
        ("point-bound",(replace(OBS[0],lo=2),)+OBS[1:],WIDTH),
        ("pre-target",OBS[:2]+(sample(2,6,7),)+OBS[3:],WIDTH),
        ("missing-opportunity",OBS[:-1],WIDTH),
        ("order-not-disjoint",OBS[:1]+(sample(1,4,8),)+OBS[2:],WIDTH),
        ("width",OBS,0),
        ("width",OBS,True),
    )
    negatives=[]
    for why,c,w in test:
        try:
            fit(c,w)
        except Refused as e:
            require(str(e)==why,"wrong-refusal")
            negatives.append(why)
        else:
            raise Refused("negative accepted")
    return {"schema":"lo003.windows.v1","nominal_hypothetical":plan,
            "actual_exact":exact,"actual_bracket":bracket,"bracket_one":positive,
            "negative_cases":negatives,"grids":exhaustive()}

if __name__=="__main__":
    if sys.argv[1:]!=["--report"]:
        raise SystemExit("usage: windows.py --report")
    print(json.dumps(report(),sort_keys=True,separators=(",",":")))
