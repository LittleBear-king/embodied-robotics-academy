"""Symbolic assembly and decode-stage ledger; no decoder/library/clock access."""
import argparse
import json
from dataclasses import dataclass, replace
from itertools import product


NAMES = """
duplicate-piece unknown-unit wrong-piece-index wrong-ingress-scope partial-is-not-ingress
wrong-generation duplicate-output wrong-clock wrong-source-link missing-dependency
invalid-order ready-wrong-object ready-wrong-revision wrapper-not-ready copied-not-ready
error-not-usable wrong-reference dependency-output-not-ready drain-not-frame-ready
late-not-timely missing-output-record unpaired-no-percentile receive-display-not-identifying
after-close-not-counted wrong-endpoint-kind
""".split()
REASONS={name:231+i for i,name in enumerate(NAMES)}
SCOPE=("cell-d","stream-q",7)
DOMAIN=("virtual-d",4)
LIMIT=10
CUTOFF=80
COUNTS={"A":2,"B":2,"C":1,"D":2,"E":1,"F":2,"G":2,"K":2}
MANIFEST=(
    ("A",("K",),None),
    ("B",("C","K"),2),
    ("C",("K",),None),
    ("D",("K",),None),
    ("D",("K",),None),
    ("E",("K",),None),
    ("F",("K",),None),
    ("G",("K",),None),
)
STAGES=((10,13,16),(28,34,35),(27,29,31),(42,46,47),
        (42,49,51),(56,None,None),(None,None,None),(71,73,None))


class Refused(Exception):
    pass


def need(ok,reason):
    if not ok:
        raise Refused(reason)


@dataclass(frozen=True)
class Piece:
    name: str
    index: int
    tick: int
    scope: tuple=SCOPE
    domain: tuple=DOMAIN
    kind: str="piece-ingress"


def assembled(pieces,counts,cutoff=CUTOFF):
    by_unit={k:{} for k in counts}
    for p in pieces:
        need(p.name in counts,"unknown-unit")
        need(p.scope==SCOPE,"wrong-ingress-scope")
        need(p.domain==DOMAIN,"wrong-clock")
        need(p.kind=="piece-ingress","wrong-endpoint-kind")
        need(0<=p.index<counts[p.name],"wrong-piece-index")
        if p.tick>cutoff:
            continue
        d=by_unit[p.name]
        need(p.index not in d,"duplicate-piece")
        d[p.index]=p.tick
    return {key:max(seen.values()) if len(seen)==counts[key] else None
            for key,seen in by_unit.items()}


def availability(raw,required):
    points=[raw[k] for k in required]
    return max(points) if all(t is not None for t in points) else None


def source(i):
    a,b,_=MANIFEST[i]
    return (*SCOPE,f"F{i}",a,b)


@dataclass(frozen=True)
class Ticket:
    src: tuple
    obj: tuple
    revision: int
    tick: int
    kind: str
    domain: tuple=DOMAIN


@dataclass(frozen=True)
class Work:
    frame: int
    scope: tuple
    src: tuple
    reference: int | None
    accepted: int | None
    wrapper: Ticket | None
    ready: Ticket | None
    error: int | None=None


def object_for(i):
    return ("surfaces-q",7,i%3,1+i//3)


def work_for(i):
    a,b,d=STAGES[i]
    obj=object_for(i)
    key=source(i)
    wrap=Ticket(key,obj,2,b,"wrapper") if b is not None else None
    ready=Ticket(key,obj,2,d,"decode-usable") if d is not None else None
    return Work(i,SCOPE,key,MANIFEST[i][2],a,wrap,ready,59 if i==5 else None)


def final_state(delta):
    return "on-time" if delta<=LIMIT else "late"


def observe(w,raw,cutoff=CUTOFF):
    need(w.scope==SCOPE,"wrong-generation")
    need(w.src==source(w.frame),"wrong-source-link")
    primary,deps,ref=MANIFEST[w.frame]
    need(w.reference==ref,"wrong-reference")
    r=raw[primary]
    e=availability(raw,(primary,*deps))
    a=w.accepted if w.accepted is None or w.accepted<=cutoff else None
    g=w.wrapper if w.wrapper is None or w.wrapper.tick<=cutoff else None
    d=w.ready if w.ready is None or w.ready.tick<=cutoff else None
    err=w.error if w.error is None or w.error<=cutoff else None
    if r is None:
        need(all(x is None for x in (a,g,d,err)),"partial-is-not-ingress")
        label="incomplete-primary"
    elif e is None:
        need(all(x is None for x in (a,g,d,err)),"missing-dependency")
        label="waiting-dependencies"
    else:
        if a is not None:
            need(a>=e,"invalid-order")
        if g is not None:
            need(a is not None and a<=g.tick,"invalid-order")
            need(g.src==w.src,"wrong-source-link")
            need(g.domain==DOMAIN,"wrong-clock")
            need(g.kind=="wrapper","wrong-endpoint-kind")
            need(g.obj==object_for(w.frame),"ready-wrong-object")
        if err is not None:
            need(g is None and d is None,"error-not-usable")
            need(a is not None and err>=a,"invalid-order")
        if d is not None:
            need(g is not None and g.tick<=d.tick,"invalid-order")
            need(d.src==w.src,"wrong-source-link")
            need(d.domain==DOMAIN,"wrong-clock")
            need(d.obj==g.obj,"ready-wrong-object")
            need(d.revision==g.revision,"ready-wrong-revision")
            causes={"copied-timestamp":"copied-not-ready","drain-closed":"drain-not-frame-ready"}
            need(d.kind=="decode-usable",causes.get(d.kind,"wrapper-not-ready"))
        label=final_state(d.tick-r) if d is not None else (
            "decode-error" if err is not None else ("wrapper-only" if g is not None else "unresolved"))
    return {"frame":f"F{w.frame}","ingress":r,"eligible":e,"accepted_job":a,
            "wrapper":g.tick if g is not None else None,"decode_usable":d.tick if d is not None else None,
            "state":label,"from_ingress":d.tick-r if d is not None else None,
            "from_eligible":d.tick-e if d is not None else None}


def nearest(values,p):
    need(len(values)>0,"unpaired-no-percentile")
    rank=(len(values)*p+99)//100
    return rank,sorted(values)[rank-1]


def quantiles(rows,col):
    values=[v[col] for v in rows if v[col] is not None]
    a,b=nearest(values,50)
    c,d=nearest(values,95)
    return {"n":len(values),"p50_rank":a,"p50":b,"p95_rank":c,"p95":d}


def group(work,raw,cutoff=CUTOFF):
    out={}
    for w in work:
        need(0<=w.frame<len(MANIFEST),"missing-output-record")
        need(w.frame not in out,"duplicate-output")
        out[w.frame]=observe(w,raw,cutoff)
    need(set(out)==set(range(len(MANIFEST))),"missing-output-record")
    rows=[out[i] for i in range(len(MANIFEST))]
    for w in work:
        d=out[w.frame]["decode_usable"]
        if w.reference is not None and d is not None:
            previous=out[w.reference]["decode_usable"]
            need(previous is not None and previous<=d,"dependency-output-not-ready")
    return rows


def classify_required(row):
    why={"wrapper-only":"wrapper-not-ready","decode-error":"error-not-usable",
         "incomplete-primary":"partial-is-not-ingress","late":"late-not-timely"}
    need(row["state"]=="on-time",why.get(row["state"],"wrapper-not-ready"))
    return True


def fixtures():
    stamps={"K":(2,6),"A":(5,8),"B":(18,20),"C":(25,),"D":(37,40),
            "E":(55,),"F":(62,),"G":(68,70)}
    packets=[Piece(k,i,t) for k in ("G","F","A","D","E","C","B","K")
             for i,t in reversed(list(enumerate(stamps[k])))]
    attempts=[work_for(i) for i in (2,1,4,3,0,7,5,6)]
    return packets,attempts


def same_worlds(raw):
    w=work_for(3)
    alternate=replace(w,ready=replace(w.ready,tick=52))
    proof=[observe(o,raw) for o in (w,alternate)]
    outer=lambda row:(row["frame"],row["ingress"],55)
    first=outer(proof[0])
    return {"same_projection":first==outer(proof[1]),"receive":first[1],"presentation":first[2],
            "end_to_end":first[2]-first[1],"decode":[o["decode_usable"] for o in proof],
            "prefix":[o["from_ingress"] for o in proof],
            "suffix":[first[2]-o["decode_usable"] for o in proof],"states":[o["state"] for o in proof]}


def drain_variant(raw):
    request=74
    remaining=work_for(4)
    remaining=replace(remaining,ready=replace(remaining.ready,tick=77))
    tail=observe(remaining,raw)
    wrapper_only=observe(work_for(7),raw)
    reached=(remaining.accepted<request<tail["decode_usable"]<=CUTOFF)
    return {"tail_frame":tail["frame"],"arrives_after_drain_request":reached,"request":request,
            "tail_ready":tail["decode_usable"],"close":CUTOFF,
            "does_not_promote_wrapper":wrapper_only["frame"] if wrapper_only["state"]=="wrapper-only" else None}


def sweeps():
    np=nd=nq=0
    for code in product(range(3),repeat=3):
        obs=[Piece("A",i,v) for i,v in enumerate(code) if v!=0]
        independent=max(code) if 0 not in code else None
        need(assembled(obs,{"A":3})["A"]==independent,"assembly sweep")
        np+=1
    for vals in product((None,0,1,2,3,4),repeat=3):
        d=dict(zip("ABC",vals))
        expect=None if None in vals else sorted(vals)[-1]
        need(availability(d,"ABC")==expect,"dependency sweep")
        nd+=1
    for v,p in product(product(range(4),repeat=4),(50,80,95)):
        _,expect=nearest(v,p)
        independent=next(x for x in range(4) if 100*sum(a<=x for a in v)>=p*len(v))
        need(expect==independent,"rank sweep")
        nq+=1
    return {"assembly_prefix":np,"dependency_pairs":nd,"ranks":nq}


def evidence():
    raw,obs=fixtures()
    complete=assembled(raw,COUNTS)
    rows=group(obs,complete)
    r=rows[1]
    v=[r[k] for k in ("ingress","eligible","accepted_job","wrapper","decode_usable")]
    witness=work_for(1)
    return {
        "rows":rows,
        "witness":{"scope":witness.scope,"domain":witness.ready.domain,
                   "F1_primary":MANIFEST[1][0],"F1_required":MANIFEST[1][1],
                   "F1_output_object":witness.ready.obj,"revision":witness.ready.revision,
                   "wrapper_kind":witness.wrapper.kind,"usable_kind":witness.ready.kind},
        "coverage":{"planned":len(rows),"primary_received":sum(x["ingress"] is not None for x in rows),
                    "usable_pairs":sum(x["decode_usable"] is not None for x in rows),
                    "ontime":sum(x["state"]=="on-time" for x in rows),"late":sum(x["state"]=="late" for x in rows),
                    "decode_error":sum(x["state"]=="decode-error" for x in rows),
                    "incomplete_primary":sum(x["state"]=="incomplete-primary" for x in rows),
                    "unresolved_wrapper":sum(x["state"]=="wrapper-only" for x in rows),
                    "completion_order":[name for _,name in sorted((a["decode_usable"],a["frame"])
                                           for a in rows if a["decode_usable"] is not None)]},
        "quantiles":{"receive_to_usable":quantiles(rows,"from_ingress"),
                     "eligible_to_usable":quantiles(rows,"from_eligible")},
        "lineage":{"completed_units":sorted(k for k,vv in complete.items() if vv is not None),
                   "shared_primary":{"D":[x["frame"] for x,m in zip(rows,MANIFEST) if m[0]=="D"]},
                   "F1_reference":f"F{MANIFEST[1][2]}","F1_split":[b-a for a,b in zip(v,v[1:])],
                   "unresolved_at_cutoff":CUTOFF},
        "split_worlds":same_worlds(complete),"drain":drain_variant(complete),"grids":sweeps(),
    }


def counterexample(name):
    inputs,out=fixtures()
    raw=assembled(inputs,COUNTS)
    if name in ("duplicate-piece","unknown-unit","wrong-piece-index","wrong-ingress-scope","wrong-endpoint-kind"):
        changes={"unknown-unit":{"name":"Z"},"wrong-piece-index":{"index":2},
                 "wrong-ingress-scope":{"scope":("cell-d","other",7)},
                 "wrong-endpoint-kind":{"kind":"first-piece-callback"}}
        assembled(inputs+[inputs[0] if name=="duplicate-piece" else replace(inputs[0],**changes[name])],COUNTS)
    elif name in ("duplicate-output","missing-output-record","dependency-output-not-ready"):
        if name=="duplicate-output":
            group(out+[out[0]],raw)
        elif name=="missing-output-record":
            group(out[:-1],raw)
        else:
            changed=replace(out[0],ready=replace(out[0].ready,tick=36))
            group([changed,*out[1:]],raw)
    elif name in ("late-not-timely","wrapper-not-ready","partial-is-not-ingress","error-not-usable"):
        ids={"late-not-timely":1,"wrapper-not-ready":7,"partial-is-not-ingress":6,"error-not-usable":5}
        classify_required(observe(work_for(ids[name]),raw))
    elif name=="after-close-not-counted":
        w=work_for(7)
        w=replace(w,ready=Ticket(w.src,w.wrapper.obj,2,81,"decode-usable"))
        need(observe(w,raw)["decode_usable"] is not None,name)
    elif name=="unpaired-no-percentile":
        nearest([],95)
    elif name=="receive-display-not-identifying":
        w=same_worlds(raw)
        need(not w["same_projection"] or w["prefix"][0]==w["prefix"][1],name)
    else:
        f=work_for(1)
        changes={"wrong-generation":{"scope":(*SCOPE[:-1],6)},
                 "wrong-clock":{"ready":replace(f.ready,domain=("different",4))},
                 "wrong-source-link":{"src":source(2)},
                 "invalid-order":{"accepted":24},
                 "ready-wrong-object":{"ready":replace(f.ready,obj=("surfaces-q",7,0,1))},
                 "ready-wrong-revision":{"ready":replace(f.ready,revision=1)},
                 "copied-not-ready":{"ready":replace(f.ready,kind="copied-timestamp")},
                 "wrong-reference":{"reference":3},
                 "drain-not-frame-ready":{"ready":replace(f.ready,kind="drain-closed")}}
        if name=="missing-dependency":
            observe(f,{**raw,"C":None})
        else:
            observe(replace(f,**changes[name]),raw)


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
