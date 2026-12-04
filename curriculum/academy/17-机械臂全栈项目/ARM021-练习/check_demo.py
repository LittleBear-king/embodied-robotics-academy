import argparse
import itertools
import json
from fractions import Fraction as F
from pathlib import Path

ANGLES=("e","n","w","s","p","m")


def check(ok,why):
    if not ok: raise SystemExit(why)


def rotate(label,x,y):
    if label=="p": return (3*x-4*y)/5,(4*x+3*y)/5
    if label=="m": return (3*x+4*y)/5,(-4*x+3*y)/5
    for _ in range(ANGLES.index(label)):
        x,y=-y,x
    return x,y


if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("report",type=Path)
    d=json.loads(p.parse_args().report.read_text())
    expected={
        "zero":[["4","0"],["7","0"],["1","0"]],
        "left_return":[["0","4"],["3","4"],["1","0"]],
        "elbow_only":[["4","0"],["4","3"],["0","1"]],
        "double_left":[["0","4"],["-3","4"],["-1","0"]],
        "folded":[["4","0"],["1","0"],["-1","0"]],
        "right_return":[["0","-4"],["3","-4"],["1","0"]],
        "non_axis":[["12/5","16/5"],["0","5"],["-4/5","3/5"]],
        "cancel":[["12/5","16/5"],["27/5","16/5"],["1","0"]],
        "coincident_tip":[["5","0"],["0","0"],["-1","0"]],
        "missing":["UNKNOWN_ANGLE"],"invalid_length":["INVALID_LENGTH"],
    }
    check(d["cards"]==expected,"manual cards differ")
    grid={(q,r,a,b):out for q,r,a,b,out in d["grid"]}
    keys={(q,r,a,b) for (a,b),q,r in itertools.product(((4,3),(1,2),(5,5)),ANGLES,ANGLES)}
    check(len(d["grid"])==len(keys)==108 and set(grid)==keys,"grid identity")
    for (q,r,a,b),out in grid.items():
        y=F(0)
        # Apply the transforms to three local points (not angle addition).
        elbow=rotate(q,F(a),y)
        def map_point(x,y):
            x,y=rotate(r,F(x),F(y))
            return rotate(q,x+a,y)
        tip=map_point(b,0)
        ray=map_point(b+1,0)
        direction=tuple(r-t for r,t in zip(ray,tip))
        calc=[[str(v) for v in p] for p in (elbow,tip,direction)]
        check(out==calc,"point transform mismatch")
        check(sum(v*v for v in elbow)==a*a,"first invariant")
        check(sum((t-e)**2 for t,e in zip(tip,elbow))==b*b,"second invariant")
        check(sum(v*v for v in direction)==1,"direction not unit")
    check(d["evidence"]=="SYNTHETIC_ONLY" and d["hardware"]=="NOT_RUN"
          and d["collision"]==d["dynamics"]=="NOT_CHECKED","scope mismatch")
    print("ARM021: 11 paper cards, 108 exact cases, synthetic only")
