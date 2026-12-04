"""Synthetic observation-opportunity ledger. No actual trace, sockets or files."""
import itertools
import json
import sys
from dataclasses import dataclass, replace
from fractions import Fraction as F

CTX=("toy-sample-plan","epoch-5","virtual-q","adopted-record")
WINDOW=(20,36)
SEAL=44
SLOTS=tuple(range(16))
LABELS=("usable","policy-skipped","reservation-failed","overwritten","pending","unresolved",
        "observations-disabled")
PATHS={("eligible","reserved","persisted"):"usable",
       ("policy-skipped",None,None):"policy-skipped",
       ("eligible","rejected",None):"reservation-failed",
       ("eligible","reserved","overwritten"):"overwritten",
       ("eligible","reserved","pending-at-seal"):"pending",
       ("eligible","reserved",None):"unresolved",
       (None,None,None):"unresolved"}

class Refused(ValueError):
    pass

@dataclass(frozen=True)
class Slot:
    opportunity:int
    subject:tuple
    tick:int
    source:str|None
    buffer:str|None
    sink:str|None
    seen_at:int|None
    outcome:str|None
    token:str|None

def need(ok,why):
    if not ok:
        raise Refused(why)

def slot(i,s="eligible",b="reserved",v="persisted",at=None,result=None,token=None):
    if v=="persisted":
        at=20+i+2 if at is None else at
        result=("flag" if i in (3,9) else "clear") if result is None else result
        token=f"ev-{i}" if token is None else token
    return Slot(i,CTX,20+i,s,b,v,at,result,token)

FULL=tuple(slot(i) for i in SLOTS)
GAPS=FULL[:10]+(slot(10,"policy-skipped",None,None),slot(11,"policy-skipped",None,None),
               slot(12,"eligible","rejected",None),slot(13,"eligible","reserved","overwritten"),
               slot(14,"eligible","reserved","pending-at-seal"),slot(15,"eligible","reserved",None))
OFF=tuple(slot(i,None,None,None) for i in SLOTS)

def inspect(r,seal,mode,seen):
    need(r.subject==CTX,"context")
    need(type(r.opportunity) is int and r.opportunity in SLOTS,"opportunity")
    need(type(r.tick) is int and r.tick==20+r.opportunity,"window-tick")
    triplet=(r.source,r.buffer,r.sink)
    need(triplet in PATHS,"impossible-stage")
    label=PATHS[triplet]
    if mode=="observers-off":
        need(triplet==(None,None,None),"disabled-stage")
        label="observations-disabled"
    if label=="usable":
        need(type(r.seen_at) is int and r.tick<=r.seen_at<seal,"seal-or-order")
        need(r.outcome in ("clear","flag"),"outcome")
        need(type(r.token) is str and r.token and r.token not in seen,"duplicate-token")
        seen.add(r.token)
    else:
        need((r.seen_at,r.outcome,r.token)==(None,None,None),"unusable-payload")
    return label

def fraction(x,n):
    return None if n==0 else str(F(x,n))

def ledger(data,mode="bounded",seal=SEAL):
    need(mode in ("bounded","zero-work","observers-off"),"mode")
    need(type(seal) is int and seal>=WINDOW[1],"seal")
    planned=() if mode=="zero-work" else SLOTS
    states={}
    seen=set()
    for r in data:
        state=inspect(r,seal,mode,seen)
        need(r.opportunity not in states,"duplicate-opportunity")
        states[r.opportunity]=(state,r.outcome)
    need(set(states)==set(planned),"opportunity-coverage")
    review={}
    scopes={"whole":planned,"light":planned[:8],"detail":planned[8:]}
    for name,ids in scopes.items():
        counts=dict.fromkeys(LABELS,0)
        flags=0
        for i in ids:
            label,val=states[i]
            counts[label]+=1
            flags+=val=="flag"
        total=len(ids)
        observed=counts["usable"]
        unknown=total-observed
        review[name]={
            "planned":total,"usable":observed,"counts":counts,"flags_seen":flags,
            "observed_flag_share":fraction(flags,observed),
            "planned_flag_share_bounds":[fraction(flags,total),fraction(flags+unknown,total)]
                  if mode!="observers-off" else None,
            "observed_coverage":fraction(observed,total) if mode!="observers-off" else None,
        }
    return {"mode":mode,"window":list(WINDOW),"seal":seal,
            "scope_reports":review,"slots":states}

def grids():
    grids=0
    tails=0
    for n in range(1,8):
        for values in itertools.product(("flag","clear","unseen"),repeat=n):
            f=values.count("flag")
            m=values.count("unseen")
            full={f+sum(items) for items in itertools.product((0,1),repeat=m)}
            need(min(full)==f and max(full)==f+m and len(full)==m+1,"range-envelope")
            grids+=1
    # Two-group pooling identity: aggregate ratio weights by captured rows,
    # while budget over planned opportunities weights by planned rows.
    for a,b in itertools.product(range(1,5),repeat=2):
        for x,y in itertools.product(range(a+1),range(b+1)):
            pooled=F(x+y,a+b)
            independent=F(a,a+b)*F(x,a)+F(b,a+b)*F(y,b)
            need(independent==pooled,"denominator-weights")
            tails+=1
    return {"possible_completions":grids,"pooling_weights":tails}

def report():
    g=ledger(GAPS)
    full=ledger(FULL)
    idle=ledger((),"zero-work")
    off=ledger(OFF,"observers-off")
    later=tuple(slot(14,at=45,result="flag") if x.opportunity==14 else x for x in GAPS)
    closed=ledger(later,seal=46)
    whole=g["scope_reports"]["whole"]
    need(whole["observed_flag_share"]=="1/5" and
         whole["planned_flag_share_bounds"]==["1/8","1/2"],"work-result")
    need(g["scope_reports"]["detail"]["planned_flag_share_bounds"]==["1/8","7/8"],"detail-result")
    need(idle["scope_reports"]["whole"]["observed_flag_share"] is None,"zero-denominator")
    need(off["scope_reports"]["whole"]["observed_coverage"] is None,"disabled-coverage")
    need(closed["scope_reports"]["whole"]["planned_flag_share_bounds"]==["3/16","1/2"],"pending-later")
    need(g==ledger(tuple(reversed(GAPS))),"row-order")
    def mut(i,**kwargs):
        return GAPS[:i]+(replace(GAPS[i],**kwargs),)+GAPS[i+1:]
    errors=(
        ("mode",lambda:ledger(GAPS,"not-a-mode")),
        ("seal",lambda:ledger(GAPS,seal=34)),
        ("context",lambda:ledger(mut(0,subject=("other",)))),
        ("opportunity",lambda:ledger(mut(0,opportunity=False))),
        ("window-tick",lambda:ledger(mut(0,tick=36))),
        ("impossible-stage",lambda:ledger(mut(10,sink="persisted"))),
        ("impossible-stage",lambda:ledger(mut(1,buffer="rejected"))),
        ("disabled-stage",lambda:ledger(GAPS,"observers-off")),
        ("seal-or-order",lambda:ledger(mut(1,seen_at=44))),
        ("seal-or-order",lambda:ledger(mut(1,seen_at=20))),
        ("outcome",lambda:ledger(mut(1,outcome="zero"))),
        ("duplicate-token",lambda:ledger(mut(1,token=GAPS[0].token))),
        ("unusable-payload",lambda:ledger(mut(15,outcome="clear"))),
        ("duplicate-opportunity",lambda:ledger(GAPS+(GAPS[10],))),
        ("opportunity-coverage",lambda:ledger(GAPS[:-1])),
        ("opportunity-coverage",lambda:ledger(GAPS,"zero-work")),
    )
    out=[]
    for code,f in errors:
        try:
            f()
        except Refused as err:
            need(str(err)==code,"wrong-failure")
            out.append(code)
        else:
            raise Refused("bad-accepted")
    return {"schema":"lo006.loss.v1","original":g,"full":full,"zero_work":idle,"off":off,
            "later_seal":closed,"negative_cases":out,"grids":grids()}

if __name__=="__main__":
    if sys.argv[1:]!=["--report"]:
        raise SystemExit("usage: sample_loss.py --report")
    print(json.dumps(report(),sort_keys=True,separators=(",",":")))
