"""Paper estimates on integer rows, logical operations and virtual windows."""
import argparse
import json
from dataclasses import dataclass, replace
from fractions import Fraction
from itertools import accumulate, product


NAMES = """
unsupported-geometry stride-too-small short-object overlap-plane untested-layout
missing-operation duplicate-operation wrong-direction wrong-domain domain-over-budget
bad-horizon out-of-window burst-over-budget missing-counter counter-scope
counter-generation counter-negative counter-wrong-span no-rephase-permission
delay-too-long silent-resolution-change quality-unproven source-unproven cleanup-unproven
""".split()
REASONS = {name:231+i for i,name in enumerate(NAMES)}


class Refused(Exception):
    pass


def need(ok,reason):
    if not ok:
        raise Refused(reason)


@dataclass(frozen=True)
class Surface:
    width: int
    height: int
    stride: int
    uv_offset: int
    cap: int
    granule: int = 16
    layout: str = "linear"


SHAPES = {
    "A":Surface(8,4,12,48,80),
    "B":Surface(8,2,12,24,48),
    "C":Surface(4,4,8,32,48),
}


def row_ranges(s):
    need(s.layout=="linear","untested-layout")
    need(s.width>0 and s.height>0 and s.width%2==0 and s.height%2==0,
         "unsupported-geometry")
    need(s.stride>=s.width,"stride-too-small")
    need(s.uv_offset >= (s.height-1)*s.stride+s.width,"overlap-plane")
    need(s.granule>0 and s.cap%s.granule==0,"short-object")
    rows = [(offset+i*s.stride,offset+i*s.stride+s.width)
            for offset,count in ((0,s.height),(s.uv_offset,s.height//2))
            for i in range(count)]
    need(rows[-1][1]<=s.cap,"short-object")
    return rows


def layout(s):
    spans = row_ranges(s)
    rows = [list(range(a//s.granule,(b-1)//s.granule+1)) for a,b in spans]
    return {"width":s.width,"height":s.height,"logical_bytes":sum(b-a for a,b in spans),
            "allocated_bytes":s.cap,"row_model_bytes":s.granule*sum(map(len,rows)),
            "distinct_covered_bytes":s.granule*len({v for row in rows for v in row}),
            "row_blocks":rows}


@dataclass(frozen=True)
class Operation:
    name: str
    direction: str
    domain: str
    object: str


WRITE=Operation("produce","W","P","orig")
PREVIEW=Operation("preview","R","P","orig")
DIRECT=(
    WRITE,PREVIEW,Operation("encode","R","P","orig"),
)
COPY=(
    WRITE,PREVIEW,Operation("src-copy","R","P","orig"),
    Operation("dst-copy","W","Q","new"),Operation("encode","R","Q","new"),
)
DOMAIN_BUDGET={"P":160,"Q":80}


def route(ops,expected,amount):
    contracts={op.name:op for op in expected}
    seen=set()
    totals={}
    for o in ops:
        need(o.name in contracts,"missing-operation")
        need(o.name not in seen,"duplicate-operation")
        seen.add(o.name)
        e=contracts[o.name]
        need(o.direction==e.direction,"wrong-direction")
        need((o.domain,o.object)==(e.domain,e.object),"wrong-domain")
        pair = totals.setdefault(o.domain,[0,0])  # [write, read]
        pair[0 if o.direction=="W" else 1] += amount
    need(seen==set(contracts),"missing-operation")
    return totals


def domain_budget(totals,budget):
    need(all(k in budget and sum(v)<=budget[k] for k,v in totals.items()),"domain-over-budget")
    return True


HORIZON=8
BLOCK=2
LIMIT=640
BACKGROUND=32
SPREAD=(0,2,4,6)
BURST=(0,1,2,3)


def windows(values,width):
    need(0<width<=len(values),"bad-horizon")
    prefix=list(accumulate(values,initial=0))
    return [prefix[i+width]-prefix[i] for i in range(len(values)-width+1)]


def scheduled(shape, arrivals, *, horizon=HORIZON):
    need(horizon==HORIZON,"bad-horizon")
    need(all(0<=t<horizon for t in arrivals),"out-of-window")
    ticks=[BACKGROUND]*horizon
    for t in arrivals:
        ticks[t]+=3*layout(shape)["row_model_bytes"]
    sums=windows(ticks,BLOCK)
    peak=max(sums)
    rate=Fraction(sum(ticks),horizon)
    mean = rate.numerator if rate.denominator==1 else str(rate)
    return {"total":sum(ticks),"mean_per_tick":mean,"peak_two_ticks":peak,
            "first_peak":sums.index(peak),"accepted_window":peak<=LIMIT}


@dataclass(frozen=True)
class Counter:
    scope: str
    generation: int
    tick: int
    subtotal: int


C0=Counter("fabric-P",7,0,1000)
C1=Counter("fabric-P",7,8,3048)


def counter_delta(left,right):
    need(left is not None and right is not None,"missing-counter")
    need(left.scope==right.scope=="fabric-P","counter-scope")
    need(left.generation==right.generation==7,"counter-generation")
    need((left.tick,right.tick)==(0,HORIZON),"counter-wrong-span")
    need(right.subtotal>=left.subtotal,"counter-negative")
    return right.subtotal-left.subtotal


@dataclass(frozen=True)
class Plan:
    permit: bool=True
    source: bool=True
    quality: bool=True
    cleanup: bool=True
    full_window: bool=True
    profile: str="A"
    arrivals: tuple=SPREAD
    max_delay: int=3
    change_ok: bool=False


def fallback(plan):
    need(plan.permit,"no-rephase-permission")
    need(plan.source,"source-unproven")
    need(plan.cleanup,"cleanup-unproven")
    need(plan.full_window,"bad-horizon")
    need(plan.profile=="A" or plan.change_ok,"silent-resolution-change")
    need(plan.quality,"quality-unproven")
    need(len(plan.arrivals)==len(BURST),"bad-horizon")
    delays=[b-a for a,b in zip(BURST,plan.arrivals)]
    need(all(0<=d<=plan.max_delay for d in delays),"delay-too-long")
    need(scheduled(SHAPES[plan.profile],plan.arrivals)["accepted_window"],"burst-over-budget")
    return ("rephase-original" if plan.profile=="A" else "approved-different-profile"),delays


def refuses(fn,reason):
    try:
        return fn()
    except Refused as exc:
        need(str(exc)==reason,str(exc))
        return False


def sweep():
    nl=nw=nf=0
    for w,h,pad,g in product((2,4,6,8),(2,4,6),(0,1,3),(2,4,8,16)):
        stride=w+pad
        count=h+h//2
        cap=((stride*count+g-1)//g)*g
        m=layout(Surface(w,h,stride,h*stride,cap,g))
        expanded=[{(r*stride+j)//g for j in range(w)} for r in range(count)]
        need(m["row_model_bytes"]==g*sum(map(len,expanded))
             and m["distinct_covered_bytes"]==g*len(set.union(*expanded))
             and m["logical_bytes"]==w*count,"layout sweep")
        nl+=1
    for ticks,width in product(product(range(3),repeat=6),(1,2,3)):
        direct=[sum(ticks[k:k+width]) for k in range(len(ticks)-width+1)]
        need(windows(ticks,width)==direct,"window sweep")
        nw+=1
    for mask in product((False,True),repeat=5):
        result=[]
        for slack in (2,3,4):
            try:
                fallback(Plan(*mask,max_delay=slack))
            except Refused:
                result.append(False)
            else:
                result.append(True)
        need(result==([False,True,True] if all(mask) else [False,False,False]),"fallback sweep")
        nf+=1
    return {"layout":nl,"window":nw,"fallback_masks":nf}


def evidence():
    profiles={name:layout(s) for name,s in SHAPES.items()}
    work={}
    for name,indices in (("A-spread",SPREAD),("A-burst",BURST),
                         ("B-burst",BURST),("C-burst",BURST)):
        work[name]=scheduled(SHAPES[name[0]],indices)
    active=profiles["A"]["logical_bytes"]
    direct=route(DIRECT,DIRECT,active)
    copy=route(COPY,COPY,active)
    delta=counter_delta(C0,C1)
    same,delays=fallback(Plan())
    changed,_=fallback(Plan(profile="C",arrivals=BURST,change_ok=True))
    return {
        "profiles":profiles,"schedule":work,
        "routes":{"direct":direct,"copy":copy,"copy_logical_read_write":sum(sum(v) for v in copy.values()),
                  "copy_budget":DOMAIN_BUDGET,
                  "copy_budget_pass":refuses(lambda:domain_budget(copy,DOMAIN_BUDGET),"domain-over-budget")},
        "counter":{"label":"synthetic-aggregate","delta":delta,"rate_per_tick":delta//HORIZON,
                   "model_in_same_span":work["A-spread"]["total"],
                   "unattributed_difference":delta-work["A-spread"]["total"],"physical_traffic":"unmeasured"},
        "fallback":{"unchanged":same,"delays":delays,
                    "short":refuses(lambda:fallback(Plan(max_delay=2)),"delay-too-long"),
                    "changed":changed,
                    "silent_resolution_change":refuses(lambda:fallback(Plan(profile="C",arrivals=BURST)),
                                                         "silent-resolution-change")},
        "grids":sweep(),
    }


def counterexample(name):
    a=SHAPES["A"]
    if name in ("unsupported-geometry","stride-too-small","short-object","overlap-plane","untested-layout"):
        case={"unsupported-geometry":{"width":7},"stride-too-small":{"stride":7},
              "short-object":{"cap":64},"overlap-plane":{"uv_offset":36},
              "untested-layout":{"layout":"opaque-tile"}}
        layout(replace(a,**case[name]))
    elif name in ("missing-operation","duplicate-operation","wrong-direction","wrong-domain","domain-over-budget"):
        change={"missing-operation":COPY[:-1],"duplicate-operation":COPY+(WRITE,),
                "wrong-direction":COPY[:3]+(replace(COPY[3],direction="R"),)+COPY[4:],
                "wrong-domain":COPY[:3]+(replace(COPY[3],domain="P"),)+COPY[4:],
                "domain-over-budget":COPY}
        totals=route(change[name],COPY,48)
        if name=="domain-over-budget":
            domain_budget(totals,DOMAIN_BUDGET)
    elif name=="bad-horizon":
        scheduled(a,BURST,horizon=7)
    elif name=="out-of-window":
        scheduled(a,(*BURST[:-1],8))
    elif name.startswith("counter-") or name=="missing-counter":
        case={"missing-counter":None,"counter-scope":replace(C1,scope="fabric-Q"),
              "counter-generation":replace(C1,generation=8),"counter-negative":replace(C1,subtotal=900),
              "counter-wrong-span":replace(C1,tick=7)}
        counter_delta(C0,case[name])
    else:
        case={"burst-over-budget":{"arrivals":BURST},"no-rephase-permission":{"permit":False},
              "delay-too-long":{"max_delay":2},
              "silent-resolution-change":{"profile":"C","arrivals":BURST},
              "quality-unproven":{"profile":"C","change_ok":True,"quality":False},
              "source-unproven":{"source":False},"cleanup-unproven":{"cleanup":False}}
        fallback(replace(Plan(),**case[name]))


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
