"""Finite synthetic settle/stability policy. No timer, process or equipment."""
import itertools
import json
import sys
from dataclasses import dataclass, replace
from fractions import Fraction as F

CTX=("toy-window-monitor","epoch-6","virtual-monotonic","step-plan-v1")
TARGET=(9,11)
TOL=F(1,2)
DWELL=3
STEP=4
FINAL=24
ROWS=((0,0,0,0),(2,6,9,10),(9,10,10,11),(10,10,10,10),
      (9,10,10,11),(10,10,10,14))

class Stop(ValueError):
    pass

@dataclass(frozen=True)
class Sample:
    context:tuple
    tick:int
    status:str
    lo:int|None
    hi:int|None

def need(v,msg):
    if not v:
        raise Stop(msg)

def normal():
    return tuple(Sample(CTX,t,"measured",v,v) for t,v in
                 enumerate(itertools.chain.from_iterable(ROWS)))

def check_rows(samples):
    idx={}
    for s in samples:
        need(s.context==CTX,"context")
        need(type(s.tick) is int and 0<=s.tick<FINAL,"tick")
        need(s.tick not in idx,"duplicate")
        need(s.status in ("measured","missing"),"status")
        if s.status=="missing":
            need((s.lo,s.hi)==(None,None),"missing-payload")
        else:
            need(type(s.lo) is int and type(s.hi) is int and 0<=s.lo<=s.hi,"bounds")
        idx[s.tick]=s
    need(set(idx)==set(range(FINAL)),"coverage")
    return idx

def band(lo,hi,lb,ub):
    if hi<lb or lo>ub:
        return "fail"
    if lb<=lo<=hi<=ub:
        return "pass"
    return "unknown"

def aggregate(ss,pair):
    unknown=False
    fail=False
    for s in ss:
        b="unknown" if s.status=="missing" else band(s.lo,s.hi,*pair)
        unknown |= b=="unknown"
        fail |= b=="fail"
    summary=None if any(s.status=="missing" for s in ss) else (
        F(sum(s.lo for s in ss),len(ss)),F(sum(s.hi for s in ss),len(ss)))
    return ("fail" if fail else "unknown" if unknown else "pass"), summary

def difference(old,new):
    if old is None or new is None:
        return "unknown",None
    lo,hi=new[0]-old[1],new[1]-old[0]
    return band(lo,hi,-TOL,TOL),(lo,hi)

def repr_bounds(xs):
    return None if xs is None else [str(x) for x in xs]

def analyze(samples):
    ix=check_rows(samples)
    baseline,zero_mean=aggregate([ix[i] for i in range(STEP)],(0,0))
    consecutive=0
    previous_result,previous_mean=None,None
    ledger=[]
    for t in range(STEP,FINAL,4):
        cells=[ix[i] for i in range(t,t+4)]
        age,mean=aggregate(cells,TARGET)
        change,bounds=(difference(previous_mean,mean) if previous_result=="pass" else
                       ("unavailable",None))
        if age=="pass":
            if consecutive>0 and change=="pass":
                consecutive+=1
            else:
                # Current window alone can start a new run; old chain not sound.
                consecutive=1
        else:
            consecutive=0
        phase=(
            "baseline-not-established" if baseline!="pass" else
            "qualified-at-this-cut" if consecutive>=DWELL else
            "known-outside-band" if age=="fail" else
            "evidence-gap" if age=="unknown" else
            "mean-shift-break" if consecutive==1 and change=="fail" else
            "adjacent-difference-unproved" if consecutive==1 and change=="unknown" else
            "dwell-incomplete"
        )
        ledger.append({"window":[t,t+4],"as_of":t+4,"point_band":age,"mean":repr_bounds(mean),
                       "mean_change":change,"difference_bounds":repr_bounds(bounds),
                       "covered":sum(s.status=="measured" for s in cells),
                       "consecutive":consecutive,"phase":phase})
        previous_result,previous_mean=age,mean
    first=next((x["as_of"] for x in ledger if x["phase"]=="qualified-at-this-cut"),None)
    return {"baseline":{"status":baseline,"mean":repr_bounds(zero_mean),"window":[0,STEP]},
            "contract":{"band":list(TARGET),"mean_change_tolerance":str(TOL),"dwell":DWELL,
                        "target_step":STEP},"ledger":ledger,"earliest_qualification_cut":first}

def edit(ss,t,**kv):
    return ss[:t]+(replace(ss[t],**kv),)+ss[t+1:]

def casebook():
    n=normal()
    n0=analyze(n)
    missing=analyze(edit(n,9,status="missing",lo=None,hi=None))
    unsure=analyze(edit(n,9,lo=10,hi=12))
    false_mean=list(n)
    for t,v in zip(range(8,12),(8,12,8,12)):
        false_mean[t]=replace(n[t],lo=v,hi=v)
    shift=list(n)
    for t in range(8,12):
        shift[t]=replace(n[t],lo=9,hi=9)
    subtle=list(n)
    for t in range(8,12):
        subtle[t]=replace(n[t],lo=9,hi=11)
    bad_zero=analyze(edit(n,1,lo=1,hi=1))
    return {"clean":n0,"missing":missing,"interval":unsure,"mean_hides_excursion":analyze(false_mean),
            "mean_shift":analyze(shift),"inside_band_change_uncertain":analyze(subtle),"bad_zero":bad_zero}

def grids():
    statuses=0
    changes=0
    for lo,hi,lb,ub in itertools.product(range(6),repeat=4):
        if lo>hi or lb>ub:
            continue
        oracle={lb<=t<=ub for t in range(lo,hi+1)}
        truth="unknown" if len(oracle)==2 else ("pass" if True in oracle else "fail")
        need(band(lo,hi,lb,ub)==truth,"band-oracle")
        statuses+=1
    intervals=[(lo,hi) for lo,hi in itertools.combinations_with_replacement(
        [F(x,2) for x in range(7)],2)]
    for old,new in itertools.product(intervals,repeat=2):
        possibles=[F(v,2)-F(u,2) for u in range(int(old[0]*2),int(old[1]*2)+1)
                   for v in range(int(new[0]*2),int(new[1]*2)+1)]
        z={-TOL<=d<=TOL for d in possibles}
        oracle="unknown" if len(z)==2 else ("pass" if True in z else "fail")
        status,r=difference(old,new)
        need(status==oracle and r==(min(possibles),max(possibles)),"change-oracle")
        changes+=1
    return {"band_cases":statuses,"adjacent_change_cases":changes}

def report():
    n=normal()
    book=casebook()
    c=book["clean"]
    need(c["earliest_qualification_cut"]==20 and
         c["ledger"][-1]["phase"]=="known-outside-band","clean-result")
    need(all(v["earliest_qualification_cut"] is None for k,v in book.items() if k!="clean"),
         "false-qualification")
    need(book["inside_band_change_uncertain"]["ledger"][2]["phase"]==
         "adjacent-difference-unproved","unknown-step")
    need(book["mean_shift"]["ledger"][2]["phase"]=="mean-shift-break","shift-step")
    need(c==analyze(tuple(reversed(n))),"order-dependent")
    negatives=(
        ("context",edit(n,5,context=("other",))),
        ("tick",edit(n,5,tick=True)),
        ("tick",edit(n,5,tick=24)),
        ("duplicate",n+(n[2],)),
        ("status",edit(n,5,status="planned")),
        ("missing-payload",edit(n,5,status="missing")),
        ("bounds",edit(n,5,lo=7,hi=6)),
        ("bounds",edit(n,5,lo=True)),
        ("coverage",n[:-1]),
    )
    rej=[]
    for code,bad in negatives:
        try:
            analyze(bad)
        except Stop as e:
            need(str(e)==code,"unexpected-error")
            rej.append(code)
        else:
            raise Stop("false-pass")
    return {"schema":"lo005.steady.v1","cases":book,"negative_cases":rej,"grids":grids()}

if __name__=="__main__":
    if sys.argv[1:]!=["--report"]:
        raise SystemExit("usage: steady.py --report")
    print(json.dumps(report(),sort_keys=True,separators=(",",":")))
