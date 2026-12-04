"""Offline synthetic fixture registration and single-axis calibration audit."""
import argparse
from fractions import Fraction as Q
import json
from pathlib import Path

FRAME = {"a":(0,0),"b":(4,0),"c":(1,2),"w":(3,3)}
OBS = {"a":(10,20),"b":(10,24),"c":(8,21),"w":(7,23)}
BASE = dict(asset="paper-head-r1", fixture="paper-jig-r3", slot="left-lip",
            replacement="paper-servo-B", generation=2, seated=True,
            points=OBS, fit=((-2,3),(0,1),(2,-1)), hold=((1,0),))
EXPECTED = {k:BASE[k] for k in ("asset","fixture","slot","replacement","generation")}
DIRECTIONS = {(4,0):0, (0,4):1, (-4,0):2, (0,-4):3}


def rotate(pt, q):
    x,y=pt
    return ((x,y),(-y,x),(-x,-y),(y,-x))[q]


def inspect(case):
    def stop(state, **kw):
        return dict(state=state, **kw)

    for field, expected in EXPECTED.items():
        if case[field] != expected:
            return stop("IDENTITY_REJECT", field=field)
    if case["seated"] is not True:
        return stop("SEATING_UNPROVEN")
    points = case["points"]
    if set(points)!=set(FRAME) or any(p is None for p in points.values()):
        return stop("MISSING_POINT")
    a,b=points["a"],points["b"]
    q=DIRECTIONS.get((b[0]-a[0],b[1]-a[1]))
    if q is None:
        return stop("UNSUPPORTED_ANCHOR")

    for key in ("c","w"):
        x,y=rotate(FRAME[key],q)
        actual=points[key]
        if actual!=(x+a[0],y+a[1]):
            return stop("WITNESS_REJECT", witness=key,
                        residual=[actual[0]-x-a[0],actual[1]-y-a[1]])
    fit=case["fit"]
    if tuple(x for x,_ in fit)!=(-2,0,2):
        return stop("FIT_CONTRACT_REJECT")
    offset=fit[1][1]
    slope=Q(fit[2][1]-fit[0][1],4)
    if slope>=0:
        return stop("CALIBRATION_DIRECTION_REJECT", slope=str(slope))
    if any(Q(y)!=offset+slope*x for x,y in fit):
        return stop("FIT_CONSISTENCY_REJECT")
    zero=-offset/slope
    if not -2<zero<2:
        return stop("ZERO_OUTSIDE_INTERIOR", candidate=str(zero))
    hold=case["hold"]
    if (len(hold)!=1 or type(hold[0][0]) is not int or
        Q(hold[0][0])!=zero or hold[0][0] in {-2,0,2}):
        return stop("NO_INDEPENDENT_ZERO_WITNESS", candidate=str(zero))
    if hold[0][1]!=0:
        return stop("ZERO_WITNESS_REJECT", observed=hold[0][1])
    return stop("PAPER_RELEASE", rotation_quarters=q, translation=list(a),
                slope=str(slope), raw_zero=str(zero))


def report():
    C = dict(points=OBS)
    cases = {
        "accepted":BASE,
        "other_slot":dict(BASE,slot="right-lip"),
        "old_generation":dict(BASE,generation=1),
        "seat_unknown":dict(BASE,seated=None),
        "missing_holdout_point":dict(BASE,points={k:v for k,v in OBS.items() if k!="w"}),
        "short_anchor":dict(BASE,points=dict(C["points"],b=(10,23))),
        "mirror":dict(BASE,points=dict(C["points"],c=(12,21),w=(13,23))),
        "moved_nonfit_point":dict(BASE,points=dict(C["points"],w=(7,24))),
        "reversed":dict(BASE,fit=((-2,-1),(0,1),(2,3))),
        "fit_middle_deviation":dict(BASE,fit=((-2,3),(0,0),(2,-1))),
        "extrapolation":dict(BASE,fit=((-2,5),(0,3),(2,1))),
        "missing_zero_observation":dict(BASE,hold=()),
        "zero_observation_wrong":dict(BASE,hold=((1,1),)),
    }
    return dict(version="BF095-paper-v1", frame=FRAME, inputs=cases,
                results={key:inspect(case) for key,case in cases.items()})


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--new-dir",type=Path)
    a=p.parse_args()
    payload=json.dumps(report(),sort_keys=True,indent=2)+"\n"
    if a.new_dir is None:
        print(payload,end="")
    else:
        a.new_dir.mkdir()
        (a.new_dir/"report.json").write_text(payload,encoding="utf-8")
