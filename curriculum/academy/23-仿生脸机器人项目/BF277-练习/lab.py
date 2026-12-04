"""Exact rational Hermite splice, only synthetic scalar trajectories."""
from fractions import Fraction as F
from pathlib import Path
import argparse
import csv

# case, p0, old-v, new sampling start position, new-v, splice length, speed cap
DATA = (
 ("corner",0,2,0,-2,2,4),
 ("small_target",0,0,4,0,3,4),
 ("short_target",0,0,4,0,1,4),
 ("interior_peak",0,1,4,0,2,2),
 ("peak_equals_cap",0,0,4,0,2,3),
 ("negative_peak",0,0,-4,0,2,3),
 ("initial_over_cap",0,5,0,0,2,4),
 ("end_over_cap",0,0,0,-5,2,4),
 ("already_match",0,2,0,2,2,4),
 ("missing_old_speed",0,None,0,1,2,4),
 ("zero_span",0,1,0,-1,0,4),
 ("position_and_rate",0,1,2,-1,2,4),
)
# Raw new track is affine start+n*v, splice instead reconnects to its endpoint.
EXPECT = ("certified","certified","over_cap","over_cap","certified","certified",
          "over_cap","over_cap","certified","missing","invalid_span","certified")

def evaluate(p0,v0,start,v1,d,cap):
    if d<=0:
        return "invalid_span", (), None, None
    if v0 is None:
        return "missing", (), None, None
    pend=start+d*v1
    # Position in normalized u: p0 + c*u + b*u^2 + a*u^3.
    c=F(d*v0)
    b=3*(pend-p0)-d*(2*v0+v1)
    a=2*(p0-pend)+d*(v0+v1)
    position=lambda u: p0+c*u+b*u*u+a*u*u*u
    speed=lambda u: (c+2*b*u+3*a*u*u)/d
    if (position(F(0)),speed(F(0)),position(F(1)),speed(F(1)))!=(p0,v0,pend,v1):
        raise RuntimeError("join constraints failed")
    tests=[F(0),F(1)]
    if a:
        stationary=F(-b,3*a)
        if 0<stationary<1:
            tests.insert(1,stationary)
    rows=tuple((u,position(u),speed(u)) for u in tests)
    peak=max(abs(row[2]) for row in rows)
    return ("over_cap" if peak>cap else "certified"),rows,peak,pend

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--new-dir",type=Path)
    out=parser.parse_args().new_dir
    rows,critical=[],[]
    for raw, expected in zip(DATA,EXPECT):
        key,p0,v0,start,v1,d,cap=raw
        status,trace,peak,end=evaluate(*raw[1:])
        if status!=expected:
            raise RuntimeError((key,status))
        jump=None if v0 is None else v1-v0
        rows.append((*raw,start-p0,jump,status,peak,end,
                     "yes" if status=="certified" else "no"))
        critical.extend((key,*point) for point in trace)
    if out:
        out.mkdir()
        for name,header,data in (
            ("cases.csv","case,p0,v0,new_start,new_v,duration,cap,direct_position_jump,direct_speed_jump,proposal_status,peak_speed,connect_position,publish",rows),
            ("extrema.csv","case,normalized_time,position,velocity",critical),
        ):
            with (out/name).open("x",encoding="utf-8",newline="") as f:
                w=csv.writer(f,lineterminator="\n")
                w.writerow(header.split(","))
                w.writerows(data)
    print(f"{len(rows)} synthetic splices; {len(critical)} exact endpoint/interior checks; "
          f"{sum(r[-1]=='yes' for r in rows)} certified")
if __name__=="__main__":
    main()
