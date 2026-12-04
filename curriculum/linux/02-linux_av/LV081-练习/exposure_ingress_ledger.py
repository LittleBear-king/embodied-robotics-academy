"""Symbolic timing ledger; no images or real timestamps are accessed."""
import argparse
import json
from dataclasses import dataclass, replace
from fractions import Fraction as F
from itertools import product


NAMES = """
duplicate-exposure duplicate-ingress unknown-frame wrong-capture-generation
wrong-receiver-generation wrong-source-clock wrong-receive-clock eof-not-exposure
pts-not-exposure copied-not-exposure callback-not-ingress invalid-row readout-unknown
duration-unknown calibration-missing calibration-outside calibration-wrong-scope
calibration-negative-slope ingress-before-last-row causality-unresolved boundary-is-unknown
missing-exposure-no-age missing-ingress-no-age no-quantile-without-pairs
receive-cannot-prove-exposure
""".split()
REASONS={name:231+i for i,name in enumerate(NAMES)}
SCOPE=("cell-q","cam-q")
SENSOR=("sensor-q",7)
RECEIVER=("recv-q",3)
LIMIT=15
ROI=2
N=8
ARRIVALS=(223,255,282,321,344,377,None,438)


class Refused(Exception):
    pass


def need(ok,reason):
    if not ok:
        raise Refused(reason)


@dataclass(frozen=True)
class Exposure:
    frame: int
    scope: tuple=SCOPE
    clock: tuple=SENSOR
    kind: str="first-row-start"
    first: int=100
    h: int=5
    row_span: int | None=8
    integration: int | None=6


@dataclass(frozen=True)
class Ingress:
    frame: int
    tick: int
    scope: tuple=SCOPE
    clock: tuple=RECEIVER
    kind: str="complete-ingress"


@dataclass(frozen=True)
class Map:
    scope: tuple=SCOPE
    source: tuple=SENSOR
    destination: tuple=RECEIVER
    anchor_x: int=100
    anchor_y: int=200
    slope: F=F(3,2)
    error: F=F(1)
    valid: tuple=(96,260)


CAL=Map()


def exp_for(i):
    return Exposure(i,first=100+20*i)


def ing_for(i):
    return Ingress(i,ARRIVALS[i])


def exposure_type(e):
    need(0<=e.frame<N and e.scope==SCOPE,"unknown-frame")
    need(e.clock[0]==SENSOR[0],"wrong-source-clock")
    need(e.clock[1]==SENSOR[1],"wrong-capture-generation")
    reasons={"eof":"eof-not-exposure","pts":"pts-not-exposure","copied":"copied-not-exposure"}
    need(e.kind=="first-row-start",reasons.get(e.kind,"eof-not-exposure"))


def ingress_type(r):
    need(0<=r.frame<N and r.scope==SCOPE,"unknown-frame")
    need(r.clock[0]==RECEIVER[0],"wrong-receive-clock")
    need(r.clock[1]==RECEIVER[1],"wrong-receiver-generation")
    need(r.kind=="complete-ingress","callback-not-ingress")


def row_interval(e,r):
    need(0<=r<e.h,"invalid-row")
    need(e.row_span is not None and e.row_span>=0 and (e.h>1 or e.row_span==0),"readout-unknown")
    need(e.integration is not None and e.integration>0,"duration-unknown")
    off=F(r*e.row_span,e.h-1) if e.h>1 else F(0)
    start=F(e.first)+off
    return start,start+e.integration


def convert(x,c):
    need(c is not None,"calibration-missing")
    need((c.scope,c.source,c.destination)==(SCOPE,SENSOR,RECEIVER),"calibration-wrong-scope")
    need(c.slope>0 and c.error>=0,"calibration-negative-slope")
    need(c.valid[0]<=x<c.valid[1],"calibration-outside")
    return F(c.anchor_y)+(x-c.anchor_x)*c.slope


def centers(e,c,r):
    exposure_type(e)
    a,b=row_interval(e,r)
    convert(F(e.first),c)  # the raw exposure anchor must itself be covered
    m=(a+b)/2
    start,nominal,end=(convert(x,c) for x in (a,m,b))
    return nominal,(start-c.error,end+c.error)


def state(limits):
    lo,hi=limits
    return "on-time" if hi<=LIMIT else ("late" if lo>LIMIT else "boundary-unknown")


def pair_age(e,r,c,row_index=ROI):
    need(e is not None,"missing-exposure-no-age")
    need(r is not None,"missing-ingress-no-age")
    exposure_type(e)
    ingress_type(r)
    need(e.frame==r.frame and e.scope==r.scope,"unknown-frame")
    m,support=centers(e,c,row_index)
    _,last=row_interval(e,e.h-1)
    last_in_receive=convert(last,c)
    need(r.tick>=last_in_receive-c.error,"ingress-before-last-row")
    need(r.tick>=last_in_receive+c.error,"causality-unresolved")
    age=F(r.tick)-m
    bounds=(age-c.error,age+c.error)
    return age,bounds,state(bounds),support


def nearest(values,bounds,p):
    need(len(values)>0 and len(values)==len(bounds),"no-quantile-without-pairs")
    j=(p*len(values)+99)//100
    return j,sorted(values)[j-1],(sorted(x[0] for x in bounds)[j-1],
                                  sorted(x[1] for x in bounds)[j-1])


def tostr(v):
    return [str(x) for x in v]


def index(seq,typ,reason):
    d={}
    for item in seq:
        typ(item)
        need(item.frame not in d,reason)
        d[item.frame]=item
    return d


def summary(exposures,receipts):
    source=index(exposures,exposure_type,"duplicate-exposure")
    obs=index(receipts,ingress_type,"duplicate-ingress")
    rows=[]
    values=[]
    bounds=[]
    for i in range(N):
        e=source.get(i)
        r=obs.get(i)
        center=centers(e,CAL,ROI)[0] if e is not None else None
        item={"frame":f"F{i}","ingress":r.tick if r is not None else None,
              "roi_center":str(center) if center is not None else None,
              "age":None,"age_interval":None,"state":"missing-both" if e is None and r is None else
              ("missing-exposure" if e is None else "missing-ingress")}
        if e is not None and r is not None:
            age,limits,label,_=pair_age(e,r,CAL)
            item.update(age=str(age),age_interval=tostr(limits),state=label)
            values.append(age)
            bounds.append(limits)
        rows.append(item)
    cover={"planned":N,"matched":len(values),
           "input_orders_differ":[f.frame for f in exposures]!=[f.frame for f in receipts]}
    stats={}
    for name in ("on-time","late","boundary-unknown","missing-exposure","missing-ingress","missing-both"):
        cover[name.replace("-","_")]=sum(x["state"]==name for x in rows)
    for label,p in (("p50",50),("p95",95)):
        k,v,b=nearest(values,bounds,p)
        stats[label]={"rank":k,"value":str(v),"interval":tostr(b)}
    return rows,cover,{"base":"matched-numeric-not-all-planned",**stats}


def worlds():
    left=(exp_for(0),ing_for(0))
    right=(replace(exp_for(0),first=96),replace(ing_for(0)))
    readings=(pair_age(*left,CAL),pair_age(*right,CAL))
    return {"same_receiver_projection":left[1]==right[1],"ingress":left[1].tick,
            "first_raw_starts":[left[0].first,right[0].first],
            "age_intervals":[tostr(q[1]) for q in readings],"classes":[q[2] for q in readings]}


def sweep():
    ng=nq=na=0
    for h,d,span in product(range(2,7),(2,4,6),(0,2,4,8)):
        e=Exposure(0,h=h,row_span=span,integration=d)
        anchor=F(e.first)
        first_mid=anchor+F(d,2)
        last_mid=first_mid+span
        for i in range(h):
            a,b=row_interval(e,i)
            x=F(i,h-1)
            need((a+b)/2==(1-x)*first_mid+x*last_mid and b-a==d,"geometry sweep")
            ng+=1
    intervalset=((0,0),(0,1),(1,2),(2,3))
    for v,p in product(product(intervalset,repeat=3),(50,95,100)):
        vals=[F(a+b,2) for a,b in v]
        k,mid,(lo,hi)=nearest(vals,v,p)
        all_possible=[sorted(c)[k-1] for c in product(*v)]
        need((lo,hi)==(min(all_possible),max(all_possible)) and lo<=mid<=hi,"quantile sweep")
        nq+=1
    for x,slope,origin in product(range(96,106),(F(1),F(3,2),F(2)),(100,200,300)):
        cal=replace(CAL,anchor_y=origin,slope=slope)
        pos=x-100
        known=origin*slope.denominator+pos*slope.numerator
        need(convert(F(x),cal)*slope.denominator==known,"affine sweep")
        na+=1
    return {"geometry":ng,"quantile":nq,"affine":na}


def fixtures():
    return ([exp_for(i) for i in (4,2,0,7,1,3,6)],[ing_for(i) for i in (0,3,7,1,5,2,4)])


def evidence():
    ex,ing=fixtures()
    rows,cover,q=summary(ex,ing)
    short,short_cover,_=summary(ex,[r for r in ing if r.frame!=5])
    roi={"frame":"F1"}
    for label,row_index in (("top",0),("mid",2),("bottom",4)):
        a,_,status,support=pair_age(exp_for(1),ing_for(1),CAL,row_index)
        roi[f"{label}_center_age"]=str(a)
        roi[f"{label}_state"]=status
        if label=="mid":
            roi["mid_exposure_support"]=tostr(support)
            roi["age_from_any_support"]=tostr((255-support[1],255-support[0]))
    shape=exp_for(1)
    return {"rows":rows,"coverage":cover,"quantiles":q,"roi":roi,"worlds":worlds(),"grids":sweep(),
            "mapping":{"scope":CAL.scope,"source":CAL.source,"destination":CAL.destination,
                       "anchors":[CAL.anchor_x,CAL.anchor_y],"slope":str(CAL.slope),"error":str(CAL.error),
                       "valid":CAL.valid,"row_count":shape.h,"row_span":shape.row_span,
                       "integration":shape.integration,"roi_row":ROI,
                       "event_kinds":[shape.kind,ing_for(1).kind]},
            "paired_absence":{"frame":short[5]["frame"],"state":short[5]["state"],
                              "planned":short_cover["planned"],"numeric_pairs":short_cover["matched"]}}


def counterexample(name):
    e=exp_for(0)
    r=ing_for(0)
    inputs,receipts=fixtures()
    if name=="duplicate-exposure":
        summary(inputs+[inputs[0]],receipts)
    elif name=="duplicate-ingress":
        summary(inputs,receipts+[receipts[0]])
    elif name in ("unknown-frame","wrong-capture-generation","wrong-source-clock",
                  "eof-not-exposure","pts-not-exposure","copied-not-exposure",
                  "readout-unknown","duration-unknown"):
        change={"unknown-frame":{"frame":8},"wrong-capture-generation":{"clock":(SENSOR[0],6)},
                "wrong-source-clock":{"clock":("other",7)},"eof-not-exposure":{"kind":"eof"},
                "pts-not-exposure":{"kind":"pts"},"copied-not-exposure":{"kind":"copied"},
                "readout-unknown":{"row_span":None},"duration-unknown":{"integration":None}}
        pair_age(replace(e,**change[name]),r,CAL)
    elif name in ("wrong-receiver-generation","wrong-receive-clock","callback-not-ingress",
                  "ingress-before-last-row","causality-unresolved"):
        change={"wrong-receiver-generation":{"clock":(RECEIVER[0],4)},
                "wrong-receive-clock":{"clock":("other",3)},"callback-not-ingress":{"kind":"callback"},
                "ingress-before-last-row":{"tick":219},"causality-unresolved":{"tick":220}}
        pair_age(e,replace(r,**change[name]),CAL)
    elif name.startswith("calibration"):
        c={"calibration-missing":None,"calibration-outside":replace(CAL,valid=(101,260)),
           "calibration-wrong-scope":replace(CAL,destination=(RECEIVER[0],10)),
           "calibration-negative-slope":replace(CAL,slope=F(-1))}
        pair_age(e,r,c[name])
    elif name=="invalid-row":
        pair_age(e,r,CAL,row_index=5)
    elif name=="boundary-is-unknown":
        need(pair_age(exp_for(1),ing_for(1),CAL)[2]!="boundary-unknown",name)
    elif name=="missing-exposure-no-age":
        pair_age(None,r,CAL)
    elif name=="missing-ingress-no-age":
        pair_age(e,None,CAL)
    elif name=="no-quantile-without-pairs":
        nearest([],[],95)
    elif name=="receive-cannot-prove-exposure":
        p=worlds()
        need(not p["same_receiver_projection"] or len(set(p["classes"]))==1,name)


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
