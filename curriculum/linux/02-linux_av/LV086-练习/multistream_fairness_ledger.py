"""A local arithmetic model of fair scheduling, not a media engine."""
import argparse
import json
from dataclasses import dataclass, replace
from fractions import Fraction as F
from itertools import product


NAMES = """
duplicate-job unknown-flow wrong-generation wrong-clock wrong-endpoint before-ready
duplicate-service outside-window overlapping-service wrong-cost-unit invalid-resource-cost
deadline-not-timely no-quantile-without-proof missing-not-success all-zero-fairness
negative-fairness-input invalid-normalizer pooled-not-fairness count-not-cost-fairness
whole-coverage-required idle-not-starved wrong-receipt receipt-before-work
receipt-outside-observation right-edge-not-admitted
""".split()
REASONS={name:231+i for i,name in enumerate(NAMES)}
FLOW="ABC"
SCOPE=("cell-f","cohort-q",7)
CLOCK=("virtual-f",4)
H=12
LIMIT={"A":6,"B":5,"C":5}
READY={"A":0,"B":0,"C":4}
SIZE={"A":8,"B":4,"C":4}


class Refused(Exception):
    pass


def need(ok,reason):
    if not ok:
        raise Refused(reason)


@dataclass(frozen=True)
class Job:
    flow: str
    seq: int
    ready: int
    deadline: int
    scope: tuple=SCOPE
    clock: tuple=CLOCK
    origin: str="decode-usable"

    @property
    def key(self):
        return f"{self.flow}{self.seq}"


def fixture(size=SIZE,ready=READY):
    return [Job(k,j,ready[k],ready[k]+LIMIT[k]) for k in FLOW for j in range(size[k])]


def plan(rows,horizon=H):
    book={}
    for p in rows:
        need(p.flow in FLOW,"unknown-flow")
        need(p.key not in book,"duplicate-job")
        need(p.scope==SCOPE,"wrong-generation")
        need(p.clock==CLOCK,"wrong-clock")
        need(p.origin=="decode-usable","wrong-endpoint")
        need(0<=p.ready<horizon,"right-edge-not-admitted")
        book[p.key]=p
    return book


def schedule(book,policy,horizon):
    # One synthetic nonpreemptive unit per slot. The list of input keys is fixed.
    remain=list(book.values())
    sequence=[]
    cursor=0
    for t in range(horizon):
        eligible=[j for j in remain if j.ready<=t]
        if not eligible:
            continue
        if policy=="fifo":
            p=min(eligible,key=lambda j:(j.ready,j.flow,j.seq))
        else:
            order=FLOW[cursor:]+FLOW[:cursor]
            p=min(eligible,key=lambda j:(order.index(j.flow),j.ready,j.seq))
            cursor=(FLOW.index(p.flow)+1)%len(FLOW)
        sequence.append((p,t))
        remain.remove(p)
    return sequence


@dataclass(frozen=True)
class Receipt:
    key: str
    tick: int
    scope: tuple=SCOPE
    clock: tuple=CLOCK
    kind: str="presented"


@dataclass(frozen=True)
class Service:
    key: str
    start: int
    end: int
    receipt: Receipt | None


def service(trace,omit=None):
    return [Service(j.key,i,i+1,Receipt(j.key,i+1) if j.key!=omit else None)
            for j,i in trace]


def verify_receipt(r,z,j,horizon):
    need(r.key==z.key==j.key and r.scope==j.scope,"wrong-receipt")
    need(r.clock==j.clock,"wrong-clock")
    need(r.kind=="presented","wrong-endpoint")
    need(z.end<=r.tick,"receipt-before-work")
    need(r.tick<=horizon,"receipt-outside-observation")
    return r.tick


def ledger(book,items,horizon=H):
    seen={}
    last=0
    for z in sorted(items,key=lambda a:a.start):
        need(z.key in book,"wrong-receipt")
        need(z.key not in seen,"duplicate-service")
        j=book[z.key]
        need(j.ready<=z.start,"before-ready")
        need(0<=z.start<z.end<=horizon and z.end-z.start==1,"outside-window")
        need(last<=z.start,"overlapping-service")
        if z.receipt is not None:
            verify_receipt(z.receipt,z,j,horizon)
        seen[z.key]=z
        last=z.end
    return seen


def timely(actual,deadline):
    return actual<=deadline


def first_bound(offered,selected,horizon):
    need(bool(offered),"idle-not-starved")
    return horizon-min(x.ready for x in offered) if not selected else None


def rank(seq,p):
    need(bool(seq),"no-quantile-without-proof")
    k=(len(seq)*p+99)//100
    return sorted(seq)[k-1]


def require_done(z):
    need(z.receipt is not None,"missing-not-success")


def ratio(values,denoms):
    need(len(values)==len(denoms) and all(d>0 for d in denoms),"invalid-normalizer")
    return [F(x,y) for x,y in zip(values,denoms)]


def jain(raw):
    x=[F(y) for y in raw]
    need(all(y>=0 for y in x),"negative-fairness-input")
    need(any(x),"all-zero-fairness")
    return sum(x)**2/(len(x)*sum(y*y for y in x))


def fairness_by_stream(data,expected):
    need(set(data)==set(expected),"pooled-not-fairness")
    return jain(data[k] for k in expected)


def whole(books):
    need(all(q["offered"]==q["proved"] for q in books.values()),"whole-coverage-required")
    return True


def resource_trace(seq,costs,unit):
    need(unit=="synthetic-work-ticks","wrong-cost-unit")
    need(all(costs[k]>0 for k in ("A","B")),"invalid-resource-cost")
    count=[seq.count(k) for k in "AB"]
    ticks=[q*costs[k] for q,k in zip(count,"AB")]
    return {"jobs":count,"resource":ticks,"count_jain":str(jain(count)),"resource_jain":str(jain(ticks))}


def required_resource_gate(summary):
    need(summary["resource_jain"]=="1","count-not-cost-fairness")


def summarize(book,chosen,horizon=H):
    ws=ledger(book,chosen,horizon)
    per={}
    pooled=[]
    for k in FLOW:
        offered=[j for j in book.values() if j.flow==k]
        selected=[ws[j.key] for j in offered if j.key in ws]
        known=[(z.receipt.tick,book[z.key]) for z in selected if z.receipt is not None]
        vals=[t-j.ready for t,j in known]
        pooled.extend(vals)
        good=sum(timely(t,j.deadline) for t,j in known)
        per[k]={"offered":len(offered),"served":len(selected),"proved":len(known),
                "on_time":good,"late":len(known)-good,"unserved":len(offered)-len(selected),
                "unknown_receipt":len(selected)-len(known),
                "first_wait":min((z.start-book[z.key].ready for z in selected),default=None),
                "unserved_lower_bound":first_bound(offered,selected,horizon),
                "p50":rank(vals,50) if vals else None,"p95":rank(vals,95) if vals else None}
    count=[per[k]["served"] for k in FLOW]
    demand=[per[k]["offered"] for k in FLOW]
    good=[per[k]["on_time"] for k in FLOW]
    fairness={"served_count":str(fairness_by_stream(dict(zip(FLOW,count)),FLOW)),
              "demand_normalized":str(jain(ratio(count,demand))),"timely_count":str(jain(good))}
    return {"sequence":[book[z.key].flow for z in sorted(chosen,key=lambda y:y.start)],"streams":per,
            "pooled":{"offered":sum(demand),"served":sum(count),"proved":len(pooled),"timely":sum(good),
                      "p50":rank(pooled,50),"p95":rank(pooled,95)},"fairness":fairness}


def sweeps():
    a=b=c=0
    for x,y,z,arr,pol in product(range(3),range(3),range(3),range(3),("fifo","rr")):
        sizes=dict(zip(FLOW,(x,y,z)))
        arrivals={"A":0,"B":0,"C":arr}
        book=plan(fixture(sizes,arrivals),4)
        actual=[(j.flow,t) for j,t in schedule(book,pol,4)]
        rotation=list(FLOW)
        want=[]
        for tick in range(4):
            has=[k for k in FLOW if arrivals[k]<=tick and sizes[k]]
            if not has:
                continue
            if pol=="fifo":
                k=min(has,key=lambda p:(arrivals[p],p))
            else:
                k=next(p for p in rotation if p in has)
                idx=rotation.index(k)+1
                rotation=rotation[idx:]+rotation[:idx]
            want.append((k,tick))
            sizes[k]-=1
        need(actual==want,"schedule sweep")
        a+=1
    for x in product(range(4),repeat=3):
        if any(x):
            # The difference to one equals dispersion of pairwise gaps.
            total=sum(k*k for k in x)*3
            spread=sum((x[i]-x[j])**2 for i,j in ((0,1),(0,2),(1,2)))
            need(jain(x)==1-F(spread,total) and jain(tuple(3*k for k in x))==jain(x),"jain sweep")
        else:
            try:
                jain(x)
            except Refused as exc:
                need(str(exc)=="all-zero-fairness","jain zero sweep")
            else:
                raise Refused("jain zero sweep")
        b+=1
    for finish,limit in product(range(6),repeat=2):
        need(timely(finish,limit)==(finish in range(limit+1)),"deadline sweep")
        c+=1
    return {"schedules":a,"jain":b,"deadlines":c}


def temporal():
    b=plan(fixture(dict.fromkeys(FLOW,3),dict.fromkeys(FLOW,0)),9)
    out={}
    for mode,policy in (("grouped","fifo"),("alternating","rr")):
        r=summarize(b,service(schedule(b,policy,9)),9)
        out[mode]={"C_first_wait":r["streams"]["C"]["first_wait"],
                   "C_timely":r["streams"]["C"]["on_time"],"count_jain":r["fairness"]["served_count"]}
    return {**out,"jobs_each":[3]*3}


def evidence():
    book=plan(fixture())
    f=service(schedule(book,"fifo",H))
    r=schedule(book,"rr",H)
    by_count=resource_trace("AB"*3,{"A":1,"B":3},"synthetic-work-ticks")
    by_ticks=resource_trace("BAAA"*2,{"A":1,"B":3},"synthetic-work-ticks")
    incomplete=summarize(book,service(r,"B1"))
    w=incomplete["streams"]["B"]
    return {"runs":{"fifo":summarize(book,f),"rr":summarize(book,service(r))},
            "variable_cost":{"by_count":by_count,"by_resource":by_ticks},
            "missing_receipt":{"flow":"B","job":"B1","served":w["served"],"proved":w["proved"],
                               "on_time":w["on_time"],"late":w["late"],"unknown_receipt":w["unknown_receipt"],
                               "total_resource_slots":incomplete["pooled"]["served"]},
            "same_final_shares":temporal(),
            "contract":{"scope":SCOPE,"clock":CLOCK,"eligible_window":[0,H],
                        "receipt_cutoff":H,"job_cost":1},"grids":sweeps()}


def counterexample(name):
    p=fixture()
    book=plan(p)
    s=service(schedule(book,"fifo",H))
    z=s[0]
    if name in ("duplicate-job","unknown-flow","wrong-generation","wrong-clock","wrong-endpoint","right-edge-not-admitted"):
        changes={"unknown-flow":{"flow":"X"},"wrong-generation":{"scope":(*SCOPE[:2],6)},
                 "wrong-clock":{"clock":("another",4)},"wrong-endpoint":{"origin":"wrapper"},
                 "right-edge-not-admitted":{"ready":12}}
        plan(p+[p[0]] if name=="duplicate-job" else [replace(p[0],**changes[name]),*p[1:]])
    elif name in ("before-ready","duplicate-service","outside-window","overlapping-service"):
        changed={"before-ready":[Service("C0",3,4,None)],"duplicate-service":[z,z],
                 "outside-window":[Service("A0",12,13,None)],
                 "overlapping-service":[z,Service("A1",0,1,None)]}
        ledger(book,changed[name])
    elif name in ("wrong-receipt","receipt-before-work","receipt-outside-observation"):
        changes={"wrong-receipt":{"key":"A1"},"receipt-before-work":{"tick":0},
                 "receipt-outside-observation":{"tick":13}}
        ledger(book,[replace(z,receipt=replace(z.receipt,**changes[name]))])
    elif name in ("wrong-cost-unit","invalid-resource-cost","count-not-cost-fairness"):
        result=resource_trace("AB"*3,{"A":0 if name=="invalid-resource-cost" else 1,"B":3},
                              "jobs" if name=="wrong-cost-unit" else "synthetic-work-ticks")
        required_resource_gate(result)
    elif name=="deadline-not-timely":
        need(timely(6,5),name)
    elif name=="no-quantile-without-proof":
        rank([],95)
    elif name=="missing-not-success":
        require_done(replace(z,receipt=None))
    elif name=="all-zero-fairness":
        jain((0,0,0))
    elif name=="negative-fairness-input":
        jain((1,1,-1))
    elif name=="invalid-normalizer":
        ratio((2,0),(3,0))
    elif name=="pooled-not-fairness":
        fairness_by_stream({"pooled":12},FLOW)
    elif name=="whole-coverage-required":
        whole(summarize(book,s)["streams"])
    elif name=="idle-not-starved":
        first_bound([],[],H)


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
