"""Synthetic thermal evidence ledger. Never reads devices, counters or clocks."""
import argparse
import json
from dataclasses import dataclass, replace
from itertools import accumulate, product


NAMES = """
missing-offer duplicate-offer wrong-generation wrong-workload misordered-stage
adoption-unresolved wrong-adoption-token wrong-engine wrong-cap-cause effective-unproven
requested-not-effective wrong-sensor wrong-phase-window cross-phase-miscount
recovery-too-early recovery-telemetry-gap recovery-late-frame fallback-not-authorized
source-unproven fallback-alias equivalence-unproven cleanup-unproven fallback-too-late
resource-unproven wrong-thermal-generation
""".split()
REASONS={name:231+i for i,name in enumerate(NAMES)}
WINDOWS=(("warm",0,40),("hot",40,80),("recovery",80,120))
TEMPS=(66,72,77,79,80,83,79,78,76,75,74,73)
EXTRA=(0,0,0,0,3,4,3,4,3,0,0,0)
SCOPE=("bench-q",7)
WORK=(8,4,"NV12","same-source","P-window-640","one-frame-per-slot")
COSTS=(2,4,3,2)
HW=("hardware",7,0)
SW=("software",7,0)
DEADLINE=8


class Refused(Exception):
    pass


def need(ok,reason):
    if not ok:
        raise Refused(reason)


@dataclass(frozen=True)
class Frame:
    ident: int
    scope: tuple
    workload: tuple
    offered: int
    ready: int
    begin: int
    end: int
    adopted: int | None
    adoption_token: tuple | None


def frames(kind):
    result=[]
    for i,extra in enumerate(EXTRA):
        if kind=="reference":
            extra=0
        a=10*i
        b=a+1
        c=b+1+(extra if kind=="queue" else 0)
        d=c+4+(0 if kind=="queue" else extra)
        observed=None if kind=="partial" and i==7 else d+1
        result.append(Frame(i,SCOPE,WORK,a,b,c,d,observed,(*SCOPE,i) if observed is not None else None))
    return result


def validate(run):
    roster={}
    for f in run:
        need(f.ident not in roster,"duplicate-offer")
        need(f.scope==SCOPE,"wrong-generation")
        need(f.workload==WORK,"wrong-workload")
        need(f.offered==10*f.ident,"wrong-phase-window")
        row(f)
        roster[f.ident]=f
    need(set(roster)==set(range(12)),"missing-offer")
    return [roster[k] for k in sorted(roster)]


def row(f):
    need(f.offered<=f.ready<=f.begin<=f.end,"misordered-stage")
    if f.adopted is not None:
        need(f.adopted>=f.end,"misordered-stage")
        need(f.adoption_token==(*f.scope,f.ident),"wrong-adoption-token")
    return [f.offered,f.adopted,f.ready-f.offered,f.begin-f.ready,
            f.end-f.begin,None if f.adopted is None else f.adopted-f.end]


def adoption(f):
    r=row(f)
    need(r[1] is not None,"adoption-unresolved")
    return r[1]


def phase(f,windows=WINDOWS):
    need(windows==WINDOWS,"wrong-phase-window")
    selected=[name for name,a,b in windows if a<=f.offered<b]
    need(len(selected)==1,"wrong-phase-window")
    return selected[0]


def phase_claim(f,name):
    need(phase(f)==name,"cross-phase-miscount")


def timely(a,b,deadline):
    return b<=a+deadline


def summary(run):
    curated=validate(run)
    rows=[row(f) for f in curated]
    result={}
    for name,_,_ in WINDOWS:
        group=[r for f,r in zip(curated,rows) if phase(f)==name]
        done=sorted(b-a for a,b,*_ in group if b is not None)
        good=sum(timely(a,b,DEADLINE) for a,b,*_ in group if b is not None)
        rank=(95*len(done)+99)//100
        result[name]={"offered":len(group),"on_time":good,"late":len(done)-good,
                      "unresolved":len(group)-len(done),
                      "p95_completed":done[rank-1] if rank else None,
                      "component_totals":[sum(r[j] for r in group if r[j] is not None) for j in range(2,6)]}
    return {"rows":rows,"phases":result}


@dataclass(frozen=True)
class Sensor:
    source: str
    generation: int
    tick: int
    temp: int | None


SENSORS=tuple(Sensor("zone-q",7,10*i,t) for i,t in enumerate(TEMPS))


def policy(temperatures):
    hot=False
    run=0
    states=[]
    for temp in temperatures:
        if temp is not None and temp>=80:
            hot=True
            run=0
        elif hot:
            run=run+1 if temp is not None and temp<=76 else 0
            if run>=2:
                hot=False
        states.append(hot)
    return states


def validate_therm(sensors):
    need(len(sensors)==12,"wrong-phase-window")
    for i,s in enumerate(sensors):
        need(s.source=="zone-q","wrong-sensor")
        need(s.generation==7,"wrong-thermal-generation")
        need(s.tick==10*i,"wrong-phase-window")
    return policy([s.temp for s in sensors])


@dataclass(frozen=True)
class Limit:
    domain: str
    sensor: str
    cause: str
    cap: int | None
    requested: int
    effective: int | None
    observed_engine: str = "engine-q"
    scope: tuple = SCOPE
    window: tuple = (40,90)

    def receipt(self):
        return {"scope":self.scope,"window":self.window,"constraint_domain":self.domain,
                "cause":self.cause,"cap":self.cap,"request_for_engine":self.requested,
                "effective_for_engine":self.effective,"engine":self.observed_engine}


CAP=Limit("engine-q","zone-q","thermal",800,1200,800)
FAN=Limit("fan-q","zone-q","fan",None,800,1200)


def bound_work(limit,state,slow,ref):
    need(limit.domain==limit.observed_engine=="engine-q","wrong-engine")
    need(limit.scope==slow.scope==ref.scope,"wrong-thermal-generation")
    need(limit.window[0]<=slow.begin<=slow.end<=limit.window[1],"wrong-phase-window")
    need(limit.sensor=="zone-q","wrong-sensor")
    need(state and limit.cause=="thermal" and limit.cap is not None and limit.cap<1200,"wrong-cap-cause")
    need(limit.effective is not None,"effective-unproven")
    need(limit.effective<=limit.cap and limit.effective<1200,"requested-not-effective")
    need(slow.end-slow.begin>ref.end-ref.begin and
         slow.begin-slow.ready==ref.begin-ref.ready,"wrong-workload")
    return True


def diagnosis(run,baseline,states,limit):
    curated=validate(run)
    if any(f.adopted is None for f in curated):
        return "unknown"
    compared=list(zip(curated,validate(baseline)))[4:8]
    if all(row(f)[2:]==row(ref)[2:] for f,ref in compared):
        return "no-regression-observed"
    if all((f.end-f.begin)==(ref.end-ref.begin) and
           (f.begin-f.ready)>(ref.begin-ref.ready) for f,ref in compared):
        need(limit.domain!="engine-q" and limit.observed_engine=="engine-q"
             and limit.effective==1200 and limit.scope==SCOPE,"wrong-engine")
        return "queue-shaped-not-attributed"
    for f,ref in compared:
        bound_work(limit,states[f.ident],f,ref)
    return "matched-thermal-fixture"


def restore(sensors,run,conditions_at):
    states=validate_therm(sensors)
    last=validate(run)[9:12]
    need(not any(states[f.ident] or sensors[f.ident].temp is None for f in last),
         "recovery-telemetry-gap")
    need(all(timely(f.offered,adoption(f),DEADLINE) for f in last),"recovery-late-frame")
    need(all(adoption(f)<=conditions_at for f in last),"recovery-too-early")
    return True


@dataclass(frozen=True)
class Fallback:
    authorized: bool=True
    source: bool=True
    target: tuple=SW
    equivalent: bool=True
    cleanup: bool=True
    resources: bool=True
    remaining: int=11


def switch(spec):
    need(spec.authorized,"fallback-not-authorized")
    need(spec.source,"source-unproven")
    need(spec.target!=HW and spec.target[0]=="software","fallback-alias")
    need(spec.equivalent,"equivalence-unproven")
    need(spec.cleanup,"cleanup-unproven")
    need(spec.resources,"resource-unproven")
    need(spec.remaining>=sum(COSTS),"fallback-too-late")
    return spec.target


def guarded(fn,reason):
    try:
        return fn()
    except Refused as exc:
        need(str(exc)==reason,str(exc))
        return False


def sweep():
    ns=nd=nf=0
    vals=(None,75,76,77,80,81)
    for vector in product(vals,repeat=4):
        expected=[]
        for n in range(1,len(vector)+1):
            segment=vector[:n]
            enters=[i for i,t in enumerate(segment) if t in (80,81)]
            exits=[i for i,(a,b) in enumerate(zip(segment,segment[1:]),1)
                   if a in (75,76) and b in (75,76)]
            expected.append(max(enters,default=-1)>max(exits,default=-1))
        need(policy(vector)==expected,"hysteresis sweep")
        ns+=1
    for components,deadline in product(product(range(4),repeat=4),range(13)):
        end=list(accumulate(components,initial=10))[-1]
        wall=list(range(10,10+deadline+1))
        need(timely(10,end,deadline)==(end in wall),"deadline sweep")
        nd+=1
    for mask in product((False,True),repeat=6):
        permit,source,fresh,eq,cleanup,res=mask
        outcome=[]
        for budget in (10,11,12):
            try:
                switch(Fallback(permit,source,SW if fresh else HW,eq,cleanup,res,budget))
            except Refused:
                outcome.append(False)
            else:
                outcome.append(True)
        need(outcome==([False,True,True] if all(mask) else [False,False,False]),"fallback sweep")
        nf+=1
    return {"hysteresis":ns,"deadline":nd,"fallback_masks":nf}


def gap_fixture():
    return (*SENSORS[:8],replace(SENSORS[8],temp=None),*SENSORS[9:])


def evidence():
    runs={k:frames(k) for k in ("reference","thermal","queue","partial")}
    b=runs["reference"]
    states=validate_therm(SENSORS)
    therm=runs["thermal"]
    gap_states=validate_therm(gap_fixture())
    resume=max(adoption(f) for f in therm[9:])
    return {
        "policy":{"temperatures":TEMPS,"states":states,"entry":10*states.index(True),
                  "clear":10*states.index(False,4),"service_return":resume},
        "runs":{k:summary(v[::-1]) for k,v in runs.items()},
        "limit_evidence":{"thermal":CAP.receipt(),"queue":FAN.receipt()},
        "diagnosis":{**{k:diagnosis(v,b,states,FAN if k=="queue" else CAP) for k,v in runs.items()},
                     "same_adoption_vector":[f.adopted for f in therm]==[f.adopted for f in runs["queue"]]},
        "recovery":{"good_tail":[f.ident for f in therm[9:]],
                    "before_117":guarded(lambda:restore(SENSORS,therm,116),"recovery-too-early"),
                    "at_117":restore(SENSORS,therm,117),"gap_clears_at":10*gap_states.index(False,4)},
        "fallback":{"cost":sum(COSTS),"exact":switch(Fallback())==SW,
                    "short":guarded(lambda:switch(Fallback(remaining=10)),"fallback-too-late"),
                    "new_provenance":SW[0]!=HW[0],"status":"eligible-not-actuated"},
        "grids":sweep(),
    }


def counterexample(name):
    b=frames("reference")
    t=frames("thermal")
    f=t[7]
    if name=="missing-offer":
        validate(t[:-1])
    elif name=="duplicate-offer":
        validate(t+[f])
    elif name in ("wrong-generation","wrong-workload","misordered-stage","wrong-adoption-token"):
        changes={"wrong-generation":{"scope":("bench-q",6)},
                 "wrong-workload":{"workload":(*WORK[:-1],"burst")},
                 "misordered-stage":{"begin":f.ready-1},
                 "wrong-adoption-token":{"adoption_token":(*SCOPE,8)}}
        t[7]=replace(f,**changes[name])
        validate(t)
    elif name=="adoption-unresolved":
        adoption(frames("partial")[7])
    elif name in ("wrong-engine","wrong-cap-cause","effective-unproven","requested-not-effective"):
        changes={"wrong-engine":{"domain":"fan-q"},"wrong-cap-cause":{"cause":"power"},
                 "effective-unproven":{"effective":None},
                 "requested-not-effective":{"requested":800,"effective":1200}}
        bound_work(replace(CAP,**changes[name]),True,f,b[7])
    elif name in ("wrong-sensor","wrong-thermal-generation"):
        change={"source":"other-zone"} if name=="wrong-sensor" else {"generation":8}
        validate_therm((*SENSORS[:6],replace(SENSORS[6],**change),*SENSORS[7:]))
    elif name=="wrong-phase-window":
        phase(f, (("hot",40,81),("recovery",81,120)))
    elif name=="cross-phase-miscount":
        phase_claim(f,"recovery")
    elif name=="recovery-too-early":
        restore(SENSORS,t,116)
    elif name=="recovery-telemetry-gap":
        restore(gap_fixture(),t,117)
    elif name=="recovery-late-frame":
        t[10]=replace(t[10],adopted=109)
        restore(SENSORS,t,119)
    else:
        changes={"fallback-not-authorized":{"authorized":False},"source-unproven":{"source":False},
                 "fallback-alias":{"target":HW},"equivalence-unproven":{"equivalent":False},
                 "cleanup-unproven":{"cleanup":False},"fallback-too-late":{"remaining":10},
                 "resource-unproven":{"resources":False}}
        switch(replace(Fallback(),**changes[name]))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    mode=parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--evidence",action="store_true")
    mode.add_argument("--reject", choices=NAMES)
    args=parser.parse_args()
    try:
        if args.evidence:
            print(json.dumps(evidence(),sort_keys=True,separators=(",",":")))
            return 0
        counterexample(args.reject)
    except Refused as exc:
        if str(exc)==args.reject:
            print("REJECT",str(exc))
            return REASONS[str(exc)]
        print("UNVERIFIED",str(exc))
        return 70
    print("UNEXPECTED_ACCEPT",args.reject)
    return 70


if __name__=="__main__":
    raise SystemExit(main())
