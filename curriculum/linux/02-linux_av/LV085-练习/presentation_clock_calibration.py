"""Finite rational clock calibration. No actual time or clock access."""
import argparse
import json
from dataclasses import dataclass, replace
from fractions import Fraction as F
from itertools import combinations_with_replacement, product


NAMES = """
wrong-anchor-role anchor-event-mismatch anchor-wrong-display anchor-wrong-reference
anchor-reused bad-anchor-spacing reversed-reference bad-bound holdout-reuses-fit
holdout-disjoint holdout-overlap-not-confirmed holdout-too-wide holdout-wrong-generation
outside-bracket stale-display-generation wrong-event-kind wrong-commit-token
wrong-decode-domain missing-endpoint-no-age causal-reversal require-timely-crossing
duplicate-plan missing-plan no-quantile-without-pairs offset-only-not-enough
""".split()
REASONS={name:231+i for i,name in enumerate(NAMES)}
SCOPE=("cell-c","panel-q","preview")
DISPLAY=("display-q",9)
REF=("reference-q",4)
N=8
LIMIT=10


class Refused(Exception):
    pass


def need(ok,reason):
    if not ok:
        raise Refused(reason)


@dataclass(frozen=True)
class Anchor:
    raw_key: str
    ref_key: str
    raw: int
    interval: tuple
    display: tuple=DISPLAY
    ref: tuple=REF
    scope: tuple=SCOPE
    purpose: str="fit"


A=Anchor("mark-A","mark-A",100,(1000,1002))
B=Anchor("mark-B","mark-B",300,(1300,1302))
H=Anchor("probe-C","probe-C",200,(1150,1152),purpose="holdout")


@dataclass(frozen=True)
class Map:
    left: Anchor
    right: Anchor


@dataclass(frozen=True)
class Verified:
    map: Map
    holdout: Anchor


def bounds(i):
    need(len(i)==2 and i[0]<=i[1],"bad-bound")
    return i


def fit(a,b,display=DISPLAY):
    need(a.purpose==b.purpose=="fit","wrong-anchor-role")
    need(a.raw_key==a.ref_key and b.raw_key==b.ref_key,"anchor-event-mismatch")
    need(a.display==b.display==display and a.scope==b.scope==SCOPE,"anchor-wrong-display")
    need(a.ref==b.ref==REF,"anchor-wrong-reference")
    need(a.raw_key!=b.raw_key,"anchor-reused")
    need(b.raw>a.raw,"bad-anchor-spacing")
    aa,bb=bounds(a.interval),bounds(b.interval)
    need(bb[0]>aa[1],"reversed-reference")
    return Map(a,b)


def slope_range(m):
    a,b=m.left,m.right
    n=b.raw-a.raw
    return F(b.interval[0]-a.interval[1],n), F(b.interval[1]-a.interval[0],n)


def project(m,x):
    a,b=m.left,m.right
    need(a.raw<=x<=b.raw,"outside-bracket")
    t=F(x-a.raw,b.raw-a.raw)
    return tuple((1-t)*aa+t*bb for aa,bb in zip(a.interval,b.interval))


def compare_intervals(predicted,observed):
    al,ah=bounds(predicted)
    bl,bh=bounds(observed)
    if bh<al or ah<bl:
        return "disjoint"
    if bl<=al and ah<=bh:
        return "contained"
    return "overlap-only"


def verify(m,w):
    a,b=m.left,m.right
    need(w.purpose=="holdout","wrong-anchor-role")
    need(w.raw_key==w.ref_key,"anchor-event-mismatch")
    need(w.raw_key not in (a.raw_key,b.raw_key),"holdout-reuses-fit")
    need((w.scope,w.display,w.ref)==(a.scope,a.display,a.ref),"holdout-wrong-generation")
    need(a.raw<w.raw<b.raw,"outside-bracket")
    lo,hi=bounds(w.interval)
    need(hi-lo<=4,"holdout-too-wide")
    result=compare_intervals(project(m,w.raw),w.interval)
    need(result!="disjoint","holdout-disjoint")
    need(result=="contained","holdout-overlap-not-confirmed")
    return Verified(m,w)


@dataclass(frozen=True)
class Presentation:
    raw: int
    token: tuple
    display: tuple=DISPLAY
    scope: tuple=SCOPE
    kind: str="presentation-event"


@dataclass(frozen=True)
class Decode:
    tick: int
    token: tuple
    domain: tuple=REF
    kind: str="decode-usable"


@dataclass(frozen=True)
class Entry:
    id: int
    p: Presentation | None
    d: Decode | None


def token(i):
    return (*SCOPE,f"F{i}",2)


def make(i,p,d):
    k=token(i)
    return Entry(i,Presentation(p,k) if p is not None else None,
                 Decode(d,k) if d is not None else None)


POINTS=(120,140,160,200,240,260,None,280)
DECS=(1022,1051,1079,1144,1195,1233,1250,None)


def classify(ab):
    lo,hi=bounds(ab)
    need(hi>=0,"causal-reversal")
    if lo<0:
        return "causality-unknown"
    return "on-time" if hi<=LIMIT else ("late" if lo>LIMIT else "boundary-unknown")


def tostr(seq):
    return [str(k) for k in seq]


def row(c,e):
    m=c.map
    p,d=e.p,e.d
    key=token(e.id)
    if p is not None:
        need((p.display,p.scope)==(m.left.display,SCOPE),"stale-display-generation")
        need(p.kind=="presentation-event","wrong-event-kind")
        need(p.token==key,"wrong-commit-token")
        y=project(m,p.raw)
    else:
        y=None
    if d is not None:
        need(d.kind=="decode-usable","wrong-event-kind")
        need(d.domain==REF,"wrong-decode-domain")
        need(d.token==key,"wrong-commit-token")
    av=None if y is None or d is None else tuple(z-d.tick for z in y)
    lab=classify(av) if av is not None else (
        "missing-both" if p is None and d is None else ("missing-presentation" if p is None else "missing-decode"))
    return {"frame":f"F{e.id}","raw_presentation":p.raw if p is not None else None,
            "decode":d.tick if d is not None else None,"mapped":tostr(y) if y is not None else None,
            "age":tostr(av) if av is not None else None,"state":lab}


def paired_row(c,e):
    result=row(c,e)
    need(result["age"] is not None,"missing-endpoint-no-age")
    return result


def full(c,entries):
    d={}
    for e in entries:
        need(0<=e.id<N,"missing-plan")
        need(e.id not in d,"duplicate-plan")
        d[e.id]=row(c,e)
    need(set(d)==set(range(N)),"missing-plan")
    return [d[i] for i in range(N)]


def rank_envelope(intervals,p):
    need(bool(intervals),"no-quantile-without-pairs")
    k=(p*len(intervals)+99)//100
    low=sorted(v[0] for v in intervals)[k-1]
    high=sorted(v[1] for v in intervals)[k-1]
    mid=sorted((a+b)/2 for a,b in intervals)[k-1]
    return k,mid,low,high


def summary(rows):
    iv=[tuple(map(F,r["age"])) for r in rows if r["age"] is not None and
        r["state"]!="causality-unknown"]
    ans={}
    for label,p in (("p50",50),("p95",95)):
        j,mid,lo,hi=rank_envelope(iv,p)
        ans[label]={"rank":j,"nominal":str(mid),"interval":tostr((lo,hi))}
    return ans


def worlds(c):
    m2=fit(A,replace(B,interval=(1310,1312)))
    distinct_probe=replace(H,interval=(1155,1157))
    c2=verify(m2,distinct_probe)
    e=make(3,200,1142)
    kept=lambda z,entry:(z.left.raw,z.left.interval,entry)
    rr=[paired_row(x,e) for x in (c,c2)]
    return {"same_first_anchor_and_frame_projection":kept(c.map,e)==kept(m2,e),
            "raw_presentation":e.p.raw,"decode":e.d.tick,
            "age_intervals":[r["age"] for r in rr],"states":[r["state"] for r in rr]}


def fresh(c):
    other=("display-q",10)
    make_new=lambda x: replace(x,display=other,interval=tuple(z+1000 for z in x.interval))
    m2=fit(make_new(A),make_new(B),other)
    verify(m2,make_new(H))
    return {"old_scope":[c.map.left.display[-1],REF[-1]],"new_scope":[m2.left.display[-1],REF[-1]],
            "same_raw":200,"old":tostr(project(c.map,200)),"new":tostr(project(m2,200))}


def probes(m):
    try:
        verify(m,replace(H,interval=(1140,1160)))
    except Refused as exc:
        need(str(exc)=="holdout-too-wide",str(exc))
        broad=True
    else:
        broad=False
    return {"contained":compare_intervals(project(m,200),H.interval),
            "offset":compare_intervals(project(m,200),(1153,1154)),
            "touching":compare_intervals(project(m,200),(1152,1153)),"broad_rejected":broad}


def sweeps():
    nf=nh=nq=0
    for x,u,y,v,i in product(range(3),range(3),range(3),range(3),range(5)):
        a=replace(A,raw=100,interval=(x,x+u))
        b=replace(B,raw=104,interval=(10+y,10+y+v))
        m=fit(a,b)
        points=[F((4-i)*a0+i*b0,4) for a0,b0 in product(a.interval,b.interval)]
        need(project(m,100+i)==(min(points),max(points)),"affine sweep")
        nf+=1
    bands=list(combinations_with_replacement(range(5),2))
    for x,y in product(bands,repeat=2):
        xx=set(range(x[0],x[1]+1))
        yy=set(range(y[0],y[1]+1))
        expect="contained" if xx<=yy else ("disjoint" if not (xx&yy) else "overlap-only")
        need(compare_intervals(x,y)==expect,"holdout sweep")
        nh+=1
    shapes=((0,0),(0,1),(1,2),(2,3))
    for x,q in product(product(shapes,repeat=3),(50,80,95)):
        k,mid,lo,hi=rank_envelope(tuple(tuple(map(F,z)) for z in x),q)
        extremes=[sorted(v)[k-1] for v in product(*x)]
        need((lo,hi)==(min(extremes),max(extremes)) and lo<=mid<=hi,"rank sweep")
        nq+=1
    return {"affine":nf,"holdout":nh,"order_intervals":nq}


def evidence():
    m=fit(A,B)
    c=verify(m,H)
    rows=full(c,[make(i,POINTS[i],DECS[i]) for i in (6,1,3,2,4,5,7,0)])
    labs=[r["state"] for r in rows]
    first,second=project(m,120),project(m,140)
    probe=paired_row(c,make(0,120,1031))
    return {"rows":rows,"quantiles":summary(rows),
            "coverage":{"planned":N,"pairs":sum(r["age"] is not None for r in rows),
                        **{j.replace("-","_"):labs.count(j) for j in
                           ("on-time","late","boundary-unknown","missing-presentation","missing-decode")}},
            "calibration":{"from_clock":m.left.display,"to_clock":m.left.ref,
                           "valid":[m.left.raw,m.right.raw],"anchor_ids":[A.raw_key,B.raw_key],
                           "slope":tostr(slope_range(m)),
                           "nominal_slope":str(sum(slope_range(m))/2),
                           "holdout_id":c.holdout.raw_key,"holdout_status":"contained",
                           "interval_at_200":tostr(project(m,200))},
            "reset":fresh(c),"worlds":worlds(c),"holdout_probes":probes(m),
            "joint_gap":{"raw":[120,140],"same_affine":tostr(a*20 for a in slope_range(m)),
                         "separate_box_subtraction":tostr((second[0]-first[1],second[1]-first[0]))},
            "causality_probe":{k:probe[k] for k in ("frame","age","state")},
            "grids":sweeps()}


def counterexample(name):
    m=fit(A,B)
    c=verify(m,H)
    a=make(0,120,1022)
    if name in ("wrong-anchor-role","anchor-event-mismatch","anchor-wrong-display","anchor-wrong-reference",
                "anchor-reused","bad-anchor-spacing","reversed-reference","bad-bound"):
        alt={"wrong-anchor-role":{"purpose":"holdout"},"anchor-event-mismatch":{"ref_key":"another"},
             "anchor-wrong-display":{"display":("outside",9)},"anchor-wrong-reference":{"ref":("outside",4)},
             "anchor-reused":{"raw_key":A.raw_key,"ref_key":A.ref_key},"bad-anchor-spacing":{"raw":100},
             "reversed-reference":{"interval":(900,902)},"bad-bound":{"interval":(1302,1300)}}
        fit(A,replace(B,**alt[name]))
    elif name.startswith("holdout"):
        alt={"holdout-reuses-fit":{"raw_key":A.raw_key,"ref_key":A.ref_key},
             "holdout-disjoint":{"interval":(1153,1154)},
             "holdout-overlap-not-confirmed":{"interval":(1152,1153)},
             "holdout-too-wide":{"interval":(1140,1160)},
             "holdout-wrong-generation":{"display":("display-q",10)}}
        verify(m,replace(H,**alt[name]))
    elif name in ("outside-bracket","stale-display-generation","wrong-event-kind","wrong-commit-token"):
        alt={"outside-bracket":{"raw":301},"stale-display-generation":{"display":("display-q",10)},
             "wrong-event-kind":{"kind":"callback-delivery"},"wrong-commit-token":{"token":token(1)}}
        paired_row(c,replace(a,p=replace(a.p,**alt[name])))
    elif name=="wrong-decode-domain":
        paired_row(c,replace(a,d=replace(a.d,domain=("outside",4))))
    elif name=="missing-endpoint-no-age":
        paired_row(c,replace(a,p=None))
    elif name=="causal-reversal":
        paired_row(c,replace(a,d=replace(a.d,tick=1033)))
    elif name=="require-timely-crossing":
        need(paired_row(c,make(1,140,1051))["state"]=="on-time",name)
    elif name in ("duplicate-plan","missing-plan"):
        entries=[make(i,POINTS[i],DECS[i]) for i in range(N)]
        full(c,entries+[entries[0]] if name=="duplicate-plan" else entries[:-1])
    elif name=="no-quantile-without-pairs":
        rank_envelope([],95)
    elif name=="offset-only-not-enough":
        s=worlds(c)
        need(not s["same_first_anchor_and_frame_projection"] or len(set(s["states"]))==1,name)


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
