"""Synthetic queue with explicit presentation receipts; no actual media or clocks."""
import argparse
import json
from dataclasses import dataclass, replace
from itertools import product


NAMES = """
duplicate-frame unknown-plan wrong-generation enqueue-before-decode select-before-enqueue
submit-before-select feedback-before-submit present-after-feedback wrong-commit wrong-surface
wrong-clock submit-not-presentation discarded-not-presented present-without-time
feedback-after-cutoff require-timely-late superseded-not-presented full-rejected-not-presented
queue-capacity-invalid wrong-lease old-lease-unreturned no-quantile-without-presentation
same-callback-not-identifying archive-cannot-drop bad-measurement-origin
""".split()
REASONS={name:231+i for i,name in enumerate(NAMES)}
SCOPE=("cell-p","route-q",7)
CLOCK=("virtual-p",4)
DECODED=(1,2,3,5,5,8,12,13)
OFFERED=(1,2,4,5,5,9,12,13)
SLOTS=(4,8,12,16,20,24)
CUTOFF=28
LIMIT=10


class Refused(Exception):
    pass


def need(ok,reason):
    if not ok:
        raise Refused(reason)


@dataclass(frozen=True)
class Frame:
    id: int
    decoded: int
    enqueue: int
    scope: tuple=SCOPE
    origin: str="decode-usable"


def frames():
    return [Frame(i,DECODED[i],OFFERED[i]) for i in (2,5,1,4,7,6,3,0)]


def validate(items,n):
    book={}
    for f in items:
        need(f.id not in book,"duplicate-frame")
        need(0<=f.id<n,"unknown-plan")
        need(f.scope==SCOPE,"wrong-generation")
        need(f.decoded<=f.enqueue,"enqueue-before-decode")
        need(f.origin=="decode-usable","bad-measurement-origin")
        book[f.id]=f
    need(set(book)==set(range(n)),"unknown-plan")
    return book


def schedule(items,slots,capacity,policy,arrivals_first=True):
    need(capacity>0,"queue-capacity-invalid")
    wait=[]
    chosen={}
    outcomes={}
    high=0

    def arrival(i):
        nonlocal high
        if len(wait)>=capacity:
            outcomes[i]="blocked-full"
        else:
            wait.append(i)
            high=max(high,len(wait))

    def select(t):
        if not wait or t not in slots:
            return
        selected=wait.pop(0 if policy=="fifo" else -1)
        chosen[selected]=t
        if policy=="latest":
            for i in wait:
                outcomes[i]="superseded"
            wait.clear()

    for t in sorted(set(slots)|set(items)):
        same=[i for i,x in enumerate(items) if x==t]
        if not arrivals_first:
            select(t)
        for i in same:
            arrival(i)
        if arrivals_first:
            select(t)
    for i in wait:
        outcomes[i]="waiting"
    return chosen,outcomes,high


@dataclass(frozen=True)
class Commit:
    frame: Frame
    slot: int
    submit: int
    surface: tuple
    token: tuple
    clock: tuple=CLOCK


@dataclass(frozen=True)
class Feedback:
    token: tuple
    surface: tuple
    arrived: int
    presented: int | None
    scope: tuple=SCOPE
    clock: tuple=CLOCK
    kind: str="presented"


@dataclass(frozen=True)
class Release:
    token: tuple
    surface: tuple
    tick: int
    scope: tuple=SCOPE


def commit_for(f,s):
    return Commit(f,s,s+1,("surface-q",7,f.id%3,1+f.id//3),(*SCOPE,f.id,s))


def feedback_for(c):
    if c.frame.id==7:
        return None
    return Feedback(c.token,c.surface,c.slot+3,c.slot+2)


def release_for(c):
    if c.frame.id==7:
        return None
    return Release(c.token,c.surface,c.slot+3)


def check_commit(c):
    f=c.frame
    need(f.origin=="decode-usable","bad-measurement-origin")
    need(f.decoded<=f.enqueue,"enqueue-before-decode")
    need(f.enqueue<=c.slot,"select-before-enqueue")
    need(c.slot<=c.submit,"submit-before-select")
    need(c.clock==CLOCK,"wrong-clock")


def present(c,feedback):
    check_commit(c)
    need(feedback is not None,"submit-not-presentation")
    need(feedback.scope==c.frame.scope and feedback.token==c.token,"wrong-commit")
    need(feedback.surface==c.surface,"wrong-surface")
    need(feedback.clock==c.clock,"wrong-clock")
    need(feedback.kind!="discarded","discarded-not-presented")
    need(feedback.kind=="presented","submit-not-presentation")
    need(feedback.presented is not None,"present-without-time")
    need(feedback.arrived>=c.submit and feedback.presented>=c.submit,"feedback-before-submit")
    need(feedback.presented<=feedback.arrived,"present-after-feedback")
    need(feedback.arrived<=CUTOFF,"feedback-after-cutoff")
    return feedback.presented


def check_release(c,lease):
    if lease is None:
        return None
    need((c.token,c.surface,c.frame.scope)==(lease.token,lease.surface,lease.scope)
         and c.submit<=lease.tick<=CUTOFF,"wrong-lease")
    return lease.tick


def check_serial(commits):
    end=-1
    for c,r in sorted(commits,key=lambda pair:pair[0].slot):
        need(end is not None and end<=c.slot,"old-lease-unreturned")
        end=check_release(c,r)


def state(d,p):
    return "on-time" if p-d<=LIMIT else "late"


def required(label):
    failures={"superseded":"superseded-not-presented","blocked-full":"full-rejected-not-presented",
              "late":"require-timely-late","pending":"submit-not-presentation"}
    need(label=="on-time",failures.get(label,"submit-not-presentation"))


def percentile(values,p):
    need(bool(values),"no-quantile-without-presentation")
    position=(len(values)*p+99)//100
    return sorted(values)[position-1]


def quant(values):
    return {"n":len(values),"p50":percentile(values,50),"p95":percentile(values,95)}


def rows_for(policy,arrivals_first=True):
    pool=validate(frames(),len(OFFERED))
    admitted,other,high=schedule([pool[i].enqueue for i in range(len(pool))],SLOTS,3,policy,arrivals_first)
    rows=[]
    commits=[]
    for i,f in sorted(pool.items()):
        c=commit_for(f,admitted[i]) if i in admitted else None
        val={"frame":f"F{i}","decoded":f.decoded,"offer_enqueue":f.enqueue,"selected":None,"submit":None,
             "presented":None,"feedback_delivered":None,"lease_release":None,"state":other.get(i,"pending")}
        if c is not None:
            check_commit(c)
            r=release_for(c)
            cb=feedback_for(c)
            commits.append((c,r))
            val.update(selected=c.slot,submit=c.submit,lease_release=check_release(c,r))
            if cb is not None and cb.arrived<=CUTOFF:
                p=present(c,cb)
                val.update(presented=p,feedback_delivered=cb.arrived,state=state(f.decoded,p))
        rows.append(val)
    check_serial(commits)
    known=[v for v in rows if v["presented"] is not None]
    states=[q["state"] for q in rows]
    ages=[v["presented"]-v["decoded"] for v in known]
    waits=[v["selected"]-v["offer_enqueue"] for v in known]
    selected_waits=[v["selected"]-v["offer_enqueue"] for v in rows if v["selected"] is not None]
    return {"rows":rows,
            "coverage":{"planned":len(rows),"selected":len(commits),"presented":len(known),
                        "on_time":states.count("on-time"),"late":states.count("late"),
                        "blocked":states.count("blocked-full"),"superseded":states.count("superseded"),
                        "pending":states.count("pending"),"high_waiting":high,
                        "pending_lease":[q["frame"] for q in rows if q["selected"] is not None and q["lease_release"] is None]},
            "quantiles":{"decode_to_present":quant(ages),"waiting_among_presented":quant(waits),
                         "waiting_among_selected":quant(selected_waits)}}


def same_callbacks():
    f=Frame(0,1,1)
    c=commit_for(f,4)
    times=(6,13)
    data=[Feedback(c.token,c.surface,15,p) for p in times]
    kept=lambda a:(a.token,a.surface,a.arrived,a.kind)
    outcomes=[present(c,a) for a in data]
    return {"same_callback_projection":kept(data[0])==kept(data[1]),"decode":f.decoded,
            "submit":c.submit,"callback":data[0].arrived,"presented":outcomes,
            "ages":[p-f.decoded for p in outcomes],"states":[state(f.decoded,p) for p in outcomes]}


def separate_release():
    c=commit_for(Frame(0,1,1),4)
    return {"scope":c.frame.scope,"clock":c.clock,
            "presented_but_unreleased":present(c,feedback_for(c))==6 and check_release(c,None) is None,
            "released_without_presentation":check_release(c,release_for(c))==7}


def archive(cov):
    need(cov["presented"]==cov["planned"],"archive-cannot-drop")
    return True


def safe_archive(cov):
    try:
        return archive(cov)
    except Refused as exc:
        need(str(exc)=="archive-cannot-drop",str(exc))
        return False


def sweeps():
    ns=nq=nt=0
    demos=(0,2,4)
    for trace,cap,pol in product(product(range(3),repeat=4),range(1,4),("fifo","latest")):
        a,d,high=schedule(trace,demos,cap,pol)
        states=["not-offered"]*4
        independent={}
        peak=0
        for tick in range(5):
            for j,item in enumerate(trace):
                if item==tick:
                    states[j]="blocked-full" if states.count("waiting")==cap else "waiting"
                    peak=max(peak,states.count("waiting"))
            waiters=sorted((trace[k],k) for k,s in enumerate(states) if s=="waiting")
            if tick in demos and waiters:
                which=waiters[0][1] if pol=="fifo" else waiters[-1][1]
                independent[which]=tick
                states[which]="selected"
                if pol=="latest":
                    states=["superseded" if s=="waiting" else s for s in states]
        reference={k:s for k,s in enumerate(states) if s!="selected"}
        need((a,d,high)==(independent,reference,peak),"schedule sweep")
        ns+=1
    for vals,p in product(product(range(4),repeat=4),(50,80,95)):
        expected=next(j for j in range(4) if 100*sum(v<=j for v in vals)>=p*4)
        need(percentile(vals,p)==expected,"rank sweep")
        nq+=1
    c=commit_for(Frame(0,1,1),4)
    for p,r in product(range(4,10),repeat=2):
        fb=Feedback(c.token,c.surface,r,p)
        try:
            present(c,fb)
        except Refused:
            passed=False
        else:
            passed=True
        need(passed==(sorted((c.submit,p,r))==[c.submit,p,r]),"presentation sweep")
        nt+=1
    return {"fifo_latest_combos":ns,"ranks":nq,"timestamp_pairs":nt}


def evidence():
    a,b=rows_for("fifo"),rows_for("latest")
    changed=rows_for("fifo",False)
    c=a["coverage"]
    d=b["coverage"]
    labels=lambda r:{f"F{i}":r["rows"][i]["state"] for i in (6,7)}
    return {"runs":{"fifo":a,"latest":b},
            "tie":{"arrivals_first":labels(a),"service_first":labels(changed)},
            "worlds":same_callbacks(),"separate_release":separate_release(),
            "decision":{"archive_fifo":safe_archive(c),"archive_latest":safe_archive(d),
                        "latest_three_timely":d["on_time"]>=3,"not_a_deployment":True},
            "grids":sweeps()}


def counterexample(name):
    f=Frame(0,1,1)
    c=commit_for(f,4)
    r=feedback_for(c)
    l=release_for(c)
    if name=="duplicate-frame":
        validate(frames()+[f],8)
    elif name in ("unknown-plan","wrong-generation","enqueue-before-decode","bad-measurement-origin"):
        changes={"unknown-plan":{"id":8},"wrong-generation":{"scope":(*SCOPE[:-1],6)},
                 "enqueue-before-decode":{"enqueue":0},"bad-measurement-origin":{"origin":"wrapper-only"}}
        validate([replace(f,**changes[name]),*(x for x in frames() if x.id!=0)],8)
    elif name=="queue-capacity-invalid":
        schedule(OFFERED,SLOTS,0,"fifo")
    elif name=="select-before-enqueue":
        present(replace(c,slot=0),r)
    elif name=="submit-before-select":
        present(replace(c,submit=3),r)
    elif name in ("feedback-before-submit","present-after-feedback","wrong-commit","wrong-surface","wrong-clock",
                  "submit-not-presentation","discarded-not-presented","present-without-time","feedback-after-cutoff"):
        diffs={"feedback-before-submit":{"arrived":4,"presented":4},"present-after-feedback":{"presented":9},
               "wrong-commit":{"token":(*SCOPE,2,4)},"wrong-surface":{"surface":("surface-q",7,0,2)},
               "wrong-clock":{"clock":("another",4)},"submit-not-presentation":{"kind":"submitted"},
               "discarded-not-presented":{"kind":"discarded"},"present-without-time":{"presented":None},
               "feedback-after-cutoff":{"arrived":29}}
        present(c,replace(r,**diffs[name]))
    elif name=="wrong-lease":
        check_release(c,replace(l,surface=("surface-q",7,0,2)))
    elif name=="old-lease-unreturned":
        present(c,r)
        nxt=commit_for(Frame(1,2,2),8)
        check_serial([(c,None),(nxt,release_for(nxt))])
    elif name=="no-quantile-without-presentation":
        percentile([],95)
    elif name=="same-callback-not-identifying":
        w=same_callbacks()
        need(not w["same_callback_projection"] or len(set(w["states"]))==1,name)
    elif name=="archive-cannot-drop":
        archive(rows_for("latest")["coverage"])
    else:
        groups={"require-timely-late":("fifo",2),"superseded-not-presented":("latest",0),
                "full-rejected-not-presented":("fifo",4)}
        policy,i=groups[name]
        required(rows_for(policy)["rows"][i]["state"])


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    mode=parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--evidence",action="store_true")
    mode.add_argument("--reject",choices=NAMES)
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
