"""LO004 finite rational affine clock mapping, internal synthetic data only."""
import itertools
import json
import sys
from dataclasses import dataclass, replace
from fractions import Fraction as F

SOURCE=("node-B","boot-B-4","logical-dev","paper-tick")
REFERENCE=("node-A","boot-A-7","logical-host","paper-tick")
REGIME="no-step-window-0-20"
METHOD="synthetic-synchronous-bracket"
D_GRID=(F(9,10),F(1),F(11,10))
O_GRID=tuple(range(98,103))
WINDOW=(0,20)

@dataclass(frozen=True)
class Anchor:
    token: str
    source: tuple
    reference: tuple
    regime: str
    method: str
    x: int
    lower: int
    upper: int

@dataclass(frozen=True)
class Event:
    token: str
    source: tuple
    regime: str
    point: int

@dataclass(frozen=True)
class Host:
    reference: tuple
    regime: str
    lower: int
    upper: int

class Rejected(ValueError):
    pass

def require(ok,why):
    if not ok:
        raise Rejected(why)

def anchor(token,x,lo,hi):
    return Anchor(token,SOURCE,REFERENCE,REGIME,METHOD,x,lo,hi)

BASE=(anchor("A",0,99,101),anchor("B",10,110,111))
WIDE=anchor("C",20,119,122)
TIGHT=anchor("C",20,121,121)
CONTRADICTION=anchor("C",20,123,123)
E1=Event("source-early",SOURCE,REGIME,5)
E2=Event("source-late",SOURCE,REGIME,15)
HOST_EDGE=Host(REFERENCE,REGIME,116,116)
HOST_AFTER=Host(REFERENCE,REGIME,120,120)

def build(rows):
    seen=set()
    used=set()
    for a in rows:
        require(a.source==SOURCE and a.reference==REFERENCE,"domain")
        require(a.regime==REGIME,"regime")
        require(a.method==METHOD,"read-method")
        require(type(a.token) is str and a.token and a.token not in seen,"anchor-id")
        seen.add(a.token)
        require(type(a.x) is int and WINDOW[0]<=a.x<=WINDOW[1],"anchor-coordinate")
        require(a.x not in used,"repeated-coordinate")
        used.add(a.x)
        require(type(a.lower) is int and type(a.upper) is int and 0<=a.lower<=a.upper,"anchor-interval")
    require(len(seen)>=2,"insufficient-anchors")
    return tuple((s,o) for s,o in itertools.product(D_GRID,O_GRID)
                 if all(a.lower<=s*a.x+o<=a.upper for a in rows))

def valid_event(e):
    require(e.source==SOURCE and e.regime==REGIME,"event-domain")
    require(type(e.token) is str and e.token,"event-token")
    require(type(e.point) is int and WINDOW[0]<=e.point<=WINDOW[1],"event-extrapolation")

def valid_host(h):
    require(h.reference==REFERENCE and h.regime==REGIME,"host-domain")
    require(type(h.lower) is int and type(h.upper) is int and 0<=h.lower<=h.upper,"host-interval")

def limits(vals):
    return [str(min(vals)),str(max(vals))] if vals else None

def report(rows,ea=E1,eb=E2,h=HOST_EDGE):
    models=build(rows)
    valid_event(ea)
    valid_event(eb)
    valid_host(h)
    require(ea.token!=eb.token,"event-duplicate")
    require(ea.point<=eb.point,"event-order")
    amap,bmap=([s*e.point+o for s,o in models] for e in (ea,eb))
    # A coupled duration keeps the same affine mapping for the two endpoints.
    coupled=[b-a for a,b in zip(amap,bmap)]
    independent=[b-a for a,b in itertools.product(amap,bmap)]
    cross=[F(ref)-dev for ref,dev in itertools.product((h.lower,h.upper),bmap)]
    if not cross:
        ordering="incompatible-model"
    elif min(cross)>0:
        ordering="host-strictly-later"
    elif max(cross)<0:
        ordering="host-strictly-earlier"
    elif min(cross)==0 and max(cross)==0:
        ordering="simultaneous-in-grid"
    elif min(cross)==0:
        ordering="host-not-earlier-but-tie-possible"
    elif max(cross)==0:
        ordering="host-not-later-but-tie-possible"
    else:
        ordering="order-unresolved"
    return {"scope":list(WINDOW),"coordinate_points":[ea.point,eb.point],
            "models":[[str(s),o] for s,o in models],
            "mapped_a":limits(amap),"mapped_b":limits(bmap),
            "same_mapping_duration":limits(coupled),"outer_unpaired_duration":limits(independent),
            "host_minus_b":limits(cross),"ordering":ordering}

def grids():
    coupled_count, anchor_count=0,0
    anchors=tuple(anchor("z",x,l,h) for x,(l,h) in itertools.product(
        (0,5,10,15,20),((98,100),(100,101),(105,110),(115,121),(121,123))))
    for first,second in itertools.combinations(anchors,2):
        if first.x==second.x:
            continue
        second=replace(second,token="y")
        got=set(build((first,second)))
        truth=set()
        for s in D_GRID:
            low=max(F(first.lower)-s*first.x,F(second.lower)-s*second.x)
            high=min(F(first.upper)-s*first.x,F(second.upper)-s*second.x)
            truth.update((s,i) for i in O_GRID if low<=i<=high)
        require(got==truth,"anchor-oracle")
        anchor_count+=1
    models=build(BASE)
    for x,y in itertools.combinations(range(21),2):
        v=report(BASE,replace(E1,point=x),replace(E2,point=y))
        model_duration=[s*(y-x) for s,_ in models]
        require(v["same_mapping_duration"]==limits(model_duration),"duration-oracle")
        left=tuple(map(F,v["outer_unpaired_duration"]))
        strict=tuple(map(F,v["same_mapping_duration"]))
        require(left[0]<=strict[0]<=strict[1]<=left[1],"outer-envelope")
        coupled_count+=1
    return {"anchor_pairs":anchor_count,"coordinate_pairs":coupled_count}

def run():
    base,wide,tight,conflict=(report(rows) for rows in (BASE,BASE+(WIDE,),BASE+(TIGHT,),
                                                      BASE+(CONTRADICTION,)))
    later=report(BASE,h=HOST_AFTER)
    require(len(base["models"])==5 and base["mapped_b"]==["229/2","233/2"],"base-expect")
    require(base==wide,"wide-anchor")
    require(tight["models"]==[["1",101],["11/10",99]],"tight-model")
    require(conflict["host_minus_b"] is None and conflict["ordering"]=="incompatible-model","conflict-model")
    require(later["ordering"]=="host-strictly-later","later-order")
    require(tight["host_minus_b"]==["0","1/2"] and
            tight["ordering"]=="host-not-earlier-but-tie-possible","tie-branch")
    require(base==report(tuple(reversed(BASE))),"input-order")
    first=BASE[0]
    negatives=(
        ("domain",lambda:report((replace(first,source=("other",)),BASE[1]))),
        ("domain",lambda:report((replace(first,reference=("other",)),BASE[1]))),
        ("regime",lambda:report((replace(first,regime="after-reset"),BASE[1]))),
        ("read-method",lambda:report((replace(first,method="receive-time-only"),BASE[1]))),
        ("anchor-id",lambda:report(BASE+(replace(TIGHT,token="A"),))),
        ("anchor-coordinate",lambda:report((replace(first,x=True),BASE[1]))),
        ("repeated-coordinate",lambda:report(BASE+(replace(TIGHT,x=10),))),
        ("anchor-interval",lambda:report((replace(first,lower=102),BASE[1]))),
        ("insufficient-anchors",lambda:report(BASE[:1])),
        ("event-domain",lambda:report(BASE,eb=replace(E2,regime="after-reset"))),
        ("event-token",lambda:report(BASE,eb=replace(E2,token=""))),
        ("event-extrapolation",lambda:report(BASE,eb=replace(E2,point=21))),
        ("event-duplicate",lambda:report(BASE,eb=replace(E2,token=E1.token))),
        ("event-order",lambda:report(BASE,eb=replace(E2,point=1))),
        ("host-domain",lambda:report(BASE,h=replace(HOST_EDGE,reference=SOURCE))),
        ("host-interval",lambda:report(BASE,h=replace(HOST_EDGE,upper=115))),
    )
    checked=[]
    for reason,op in negatives:
        try:
            op()
        except Rejected as err:
            require(str(err)==reason,"wrong-rejection")
            checked.append(reason)
        else:
            raise Rejected("negative-accepted")
    return {"schema":"lo004.clock-domains.v1","base":base,"wide":wide,"tight":tight,
            "conflict":conflict,"strict_order":later,"negative_cases":checked,"grids":grids()}

if __name__=="__main__":
    if sys.argv[1:]!=["--report"]:
        raise SystemExit("usage: clocks.py --report")
    print(json.dumps(run(),sort_keys=True,separators=(",",":")))
