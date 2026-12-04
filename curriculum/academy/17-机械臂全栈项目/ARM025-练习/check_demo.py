import argparse
import itertools
import json
from fractions import Fraction as F
from pathlib import Path


def check(ok,why):
    if not ok: raise SystemExit(why)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("report",type=Path)
    args=p.parse_args()
    d=json.loads(args.report.read_text())
    refs={
        "lateral_open":["WITHIN_CAP",["0","-1/30"],"1/30","3"],
        "lateral_middle":["EXCEEDS_CAP",["3/64","-113/960"],"113/960","96/113"],
        "lateral_narrow":["EXCEEDS_CAP",["63/640","-449/1920"],"449/1920","192/449"],
        "lateral_near":["EXCEEDS_CAP",["1023/2560","-7169/7680"],"7169/7680","768/7169"],
        "lateral_mirror":["EXCEEDS_CAP",["-63/640","449/1920"],"449/1920","192/449"],
        "vertical_near":["WITHIN_CAP",["1/40","-1/40"],"1/40","4"],
        "horizontal_singular":["NO_DIRECTION",None,None,None],
        "vertical_at":["FEASIBLE_NONUNIQUE",None,None,None],
        "vertical_at_cap":["FEASIBLE_NONUNIQUE",None,None,None],
        "vertical_at_over":["CAP_BLOCKED_NONUNIQUE",None,None,None],
        "zero":["WITHIN_CAP",["0","0"],"0",None],
    }
    check(d["cards"]==refs,"manual cards mismatch")
    rows={(a,b,F(t),vx,vy,F(cap)):result for a,b,t,vx,vy,cap,result in d["grid"]}
    keys={(a,b,t,vx,vy,cap) for (a,b),t,(vx,vy),cap in itertools.product(
      ((40,30),(20,20)),(-F(1,4),F(0),F(1,4),F(1,16)),
      ((1,0),(0,1),(-1,0),(1,1),(0,0),(0,10)),(F(1,10),F(1,20)))}
    check(len(d["grid"])==len(keys)==96 and set(rows)==keys,"grid identity")
    for (a,b,t,x,y,cap),(label,rates,largest,scaling) in rows.items():
        if t==0:
            # Forward images of the four speed-box corners.
            values=[(a+b)*v1+b*v2 for v1,v2 in itertools.product((-cap,cap),repeat=2)]
            expected="NO_DIRECTION" if x else "FEASIBLE_NONUNIQUE" if min(values)<=y<=max(values) else "CAP_BLOCKED_NONUNIQUE"
            check(label==expected and rates is largest is scaling is None,"singular distinction")
            continue
        z1,z2=map(F,rates)
        # Forward check with common-denominator rotated distal link.
        check(-2*b*t*(z1+z2)==x*(1+t*t),"horizontal round trip")
        check(a*(1+t*t)*z1+b*(1-t*t)*(z1+z2)==y*(1+t*t),"vertical round trip")
        peak=max(abs(z1),abs(z2))
        check(F(largest)==peak and (F(scaling)==cap/peak if peak else scaling is None),"cap scaling")
        check(label==("WITHIN_CAP" if -cap<=z1<=cap and -cap<=z2<=cap else "EXCEEDS_CAP"),"cap")
    chart=args.report.with_name("chart.txt").read_text().splitlines()[3:]
    check(len(chart)==7 and "no direction" in chart[-1],"chart rows")
    prev=0
    for line,label in zip(chart[:-1],("1","1/2","1/4","1/8","1/16","1/32")):
        x,y2,bar=line.split("|")
        check(x.strip()==label and len(bar.strip())>=prev,"chart order")
        prev=len(bar.strip())
    check(d["evidence"]=="SYNTHETIC_ONLY" and d["hardware"]=="NOT_RUN" and
          d["finite_move"]=="NOT_SOLVED" and d["pose_millimeters_per_second"]=="MATH_TARGET_ONLY","scope")
    print("ARM025: 11 synthetic cards, 96 target-cap cells, 7 chart rows")
